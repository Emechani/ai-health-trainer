"""기존 Gemini SDK를 사용하는 기능별 호출·오류·동시 요청 관리."""
import hashlib
import logging
import os
import random
import time
import uuid
from types import SimpleNamespace

from django.core.cache import cache
from google.api_core import exceptions

logger = logging.getLogger(__name__)


class AIError(Exception):
    def __init__(self, message, code='unavailable', retry_after=0, request_id=''):
        super().__init__(message)
        self.code = code
        self.retry_after = retry_after
        self.request_id = request_id


def log_failure(exc, feature, model_name, request_id, attempt, *, retrying=False):
    # 예외 원문·traceback에는 키/URL/요청 내용이 섞일 수 있어 허용한 메타데이터만 기록합니다.
    error = exc if isinstance(exc, AIError) else provider_error(exc)
    status = getattr(exc, 'code', None)
    status = int(status) if isinstance(status, int) else '-'
    model_label = ''.join(c for c in str(model_name)[:120] if c.isalnum() or c in '-_./')
    logger.warning(
        'Gemini failure request_id=%s feature=%s model=%s category=%s http_status=%s exception=%s attempt=%s retrying=%s',
        request_id, feature, model_label, error.code, status, type(exc).__name__, attempt, retrying,
    )
    error.request_id = request_id
    return error


MODEL_SETTINGS = {
    'chat': 'AI_CHAT_MODEL', 'meal_plan': 'AI_MEAL_MODEL',
    'nutrition_advice': 'AI_NUTRITION_MODEL', 'food_analysis': 'AI_IMAGE_MODEL',
    'exercise': 'AI_EXERCISE_MODEL', 'feedback': 'AI_FEEDBACK_MODEL',
    'weekly_goal': 'WEEKLY_GOAL_MODEL',
}


def model_for(feature):
    default = 'gemini-3.5-flash-lite' if feature == 'weekly_goal' else (
        os.environ.get('GEMINI_MODEL', '').strip() or 'gemini-3.6-flash')
    return os.environ.get(MODEL_SETTINGS[feature], '').strip() or default


def candidate_models(feature, explicit_model=None):
    primary = explicit_model or model_for(feature)
    # 빈 문자열은 폴백 비활성화, 미설정은 기본 예비 모델 사용입니다.
    fallbacks = os.environ.get('GEMINI_FALLBACK_MODELS', 'gemini-3.5-flash-lite').split(',')
    return list(dict.fromkeys(name.strip() for name in [primary, *fallbacks] if name.strip()))[:3]


def bounded_setting(name, default, low, high):
    try:
        return max(low, min(high, int(os.environ.get(name, default))))
    except (ValueError, TypeError):
        return default


def provider_error(exc):
    # 외부 예외 원문이나 인증 정보 대신 고정 안내만 반환합니다.
    if isinstance(exc, exceptions.TooManyRequests):
        return AIError('AI 요청 한도 또는 할당량을 초과했습니다. 사용량을 확인하고 잠시 후 다시 시도해 주세요.', 'rate_limit', 60)
    if isinstance(exc, (exceptions.Unauthorized, exceptions.Forbidden)):
        return AIError('AI 인증 또는 사용 권한을 확인해 주세요.', 'authentication')
    if isinstance(exc, exceptions.NotFound):
        return AIError('설정된 AI 모델을 찾을 수 없습니다. 모델 설정을 확인해 주세요.', 'model')
    if isinstance(exc, exceptions.BadRequest):
        return AIError('AI 요청 형식이나 모델 지원 기능을 확인해 주세요.', 'request')
    if isinstance(exc, (exceptions.GatewayTimeout, TimeoutError)):
        return AIError('AI 응답 시간이 초과되었습니다. 잠시 후 다시 시도해 주세요.', 'timeout', 15)
    if isinstance(exc, exceptions.ServiceUnavailable):
        return AIError('현재 AI 모델에 요청이 몰렸거나 서비스가 불안정합니다. 잠시 후 다시 시도해 주세요.', 'overload', 15)
    return AIError('AI 연결 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.')


def generate(user, feature, contents, sdk, *, model_name=None, json_mode=False, cache_seconds=0):
    request_id = uuid.uuid4().hex[:12]
    api_key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not api_key:
        error = AIError('AI 연결 설정이 필요합니다. 관리자에게 문의해 주세요.', 'configuration')
        raise log_failure(error, feature, model_name or model_for(feature), request_id, 0)
    candidates = candidate_models(feature, model_name)
    model_name = candidates[0]
    project = hashlib.sha256(api_key.encode()).hexdigest()[:16]
    lock_key = f'ai:lock:{user.pk}:{feature}'
    result_prefix = None
    if cache_seconds and isinstance(contents, str):
        digest = hashlib.sha256(contents.encode()).hexdigest()
        result_prefix = f'ai:result:{project}:{user.pk}:{feature}'
        for candidate in candidates:
            model_key = hashlib.sha256(candidate.encode()).hexdigest()[:16]
            stored = cache.get(f'{result_prefix}:{model_key}:{digest}')
            if stored is not None:
                return SimpleNamespace(text=stored)
    token = uuid.uuid4().hex
    if not cache.add(lock_key, token, timeout=120):
        error = AIError('같은 AI 요청을 처리 중입니다. 잠시 기다려 주세요.', 'busy', 3)
        raise log_failure(error, feature, model_name, request_id, 0)
    try:
        timeout = bounded_setting('AI_TIMEOUT_SECONDS', 18, 5, 20)
        deadline = time.monotonic() + bounded_setting('AI_TOTAL_TIMEOUT_SECONDS', 40, 5, 60)
        retries = bounded_setting('AI_TRANSIENT_RETRIES', 1, 0, 1)
        sdk.configure(api_key=api_key)
        last_error = None
        for index, model_name in enumerate(candidates):
            has_next = index < len(candidates)-1
            model_key = hashlib.sha256(model_name.encode()).hexdigest()[:16]
            cooldown_key = f'ai:cooldown:{project}:{model_key}'
            cooldown = cache.get(cooldown_key)
            if cooldown:
                seconds = max(1, int(cooldown['until']-time.time()+1))
                last_error = log_failure(AIError(cooldown['message'], cooldown['code'], seconds),
                                         feature, model_name, request_id, 0)
                if last_error.code in ('overload', 'timeout'):
                    continue
                raise last_error
            # 예비 모델이 남으면 동일 모델 재시도보다 전환을 우선합니다.
            attempts = 1 if has_next else 1+retries
            model = sdk.GenerativeModel(model_name)
            for attempt in range(attempts):
                remaining = deadline-time.monotonic()
                if remaining < 1:
                    raise last_error or log_failure(AIError('AI 전체 대기 시간이 초과되었습니다.', 'timeout', 15),
                                                   feature, model_name, request_id, 0)
                try:
                    options = {'request_options': {'timeout': min(timeout, remaining), 'retry': None}}
                    if json_mode:
                        options['generation_config'] = {'response_mime_type': 'application/json'}
                    response = model.generate_content(contents, **options)
                    text = response.text
                    if not isinstance(text, str) or not text.strip():
                        raise AIError('AI 응답이 비어 있습니다. 잠시 후 다시 시도해 주세요.', 'response')
                    if result_prefix:
                        cache.set(f'{result_prefix}:{model_key}:{digest}', text, timeout=min(cache_seconds, 300))
                    cache.delete(cooldown_key)
                    return SimpleNamespace(text=text)
                except AIError as exc:
                    raise log_failure(exc, feature, model_name, request_id, attempt+1)
                except Exception as exc:
                    transient = isinstance(exc, (exceptions.ServiceUnavailable, exceptions.GatewayTimeout, TimeoutError))
                    last_error = log_failure(exc, feature, model_name, request_id, attempt+1,
                                             retrying=transient and (has_next or attempt+1 < attempts) and deadline-time.monotonic() > 1)
                    if last_error.retry_after:
                        cache.set(cooldown_key, {'until': time.time()+last_error.retry_after,
                            'message': str(last_error), 'code': last_error.code}, timeout=last_error.retry_after)
                    if not transient:
                        raise last_error from None
                    if has_next:
                        break
                    if attempt+1 < attempts and deadline-time.monotonic() > 2:
                        time.sleep(0.75+random.uniform(0, 0.25))
                        continue
                    raise last_error from None
        raise last_error or AIError('AI 연결 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.', request_id=request_id)
    except AIError:
        raise
    except Exception as exc:
        raise log_failure(exc, feature, model_name, request_id, 0) from None
    finally:
        # 잠금 만료 뒤 새 요청이 잡은 잠금을 이전 요청이 해제하지 않습니다.
        if cache.get(lock_key) == token:
            cache.delete(lock_key)
