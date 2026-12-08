# 공통 AI 트레이너

홈·달력·목표 실천·운동·식사 기록·프로필 및 관련 수정 화면에서 공통 대화 패널을 엽니다. 같은 계정의 대화를 날짜별로 불러옵니다. 닫기는 저장 중인 요청을 취소하지 않으며, 다른 페이지에서는 패널을 다시 열어 저장 결과를 확인합니다.

## 대화 방식

- 일반 상담: 프로필·최근 기록·주간 계획을 참고하는 기존 상담입니다. 자동 저장·설정 변경을 하지 않습니다.
- 수정하기: 자연어 요청을 허용된 단일 작업으로 분류합니다. 조회는 결과를 보여 주고, 저장·삭제는 변경안 확인 후 적용합니다.

## 지원 범위

| 작업 | 예시·필수 정보 |
| --- | --- |
| 날짜별 기록 조회 | “2026-12-08에 어떤 운동을 했는지 찾아줘” — 운동·식사·체중·Health 걸음 수 |
| Google 일정 조회 | “내일 일정 알려줘” — Calendar 읽기 권한 필요, 한 날짜 최대 100건 |
| Google 연결 확인 | 저장된 인증·권한 설정 확인. 실제 API 정상 응답이나 승인 완료를 보장하지 않음 |
| 운동 추가·수정·삭제 | 날짜, 종목, 시작·종료 시간 필수. 거리·걸음 수 선택. 수정·삭제 대상이 여러 개면 먼저 조회하여 한 건 지정 |
| 식사 추가·수정·삭제 | 날짜, 식사 종류, 음식 이름 필수. 미입력 영양값은 미분석으로 저장. 사진 분석은 기존 식사 화면 이용 |
| 체중 기록 | 특정 날짜 체중 추가·변경·삭제. 미래 날짜 금지, 최신 체중은 기존 record_weight 처리 재사용 |
| 프로필·체중 목표 | 닉네임, 색상, 시작·현재·목표 체중. 목표 변경 후 새 주간 계획은 별도로 생성 |
| 운동 습관 | 경험, 가능한 일수·시간, 선호 종목 |
| 음식 조건 | 선호 음식, 알레르기·제한 조건. 기존 계획의 식단이 자동 재생성되지는 않음 |
| 화면 모드 | 라이트·다크·기기 설정. 현재 브라우저에 적용 |
| 이번 주 계획 | 기존 plan_revision 검증·미리보기·승인 로직 재사용 |

AI가 빠진 필수 정보를 임의로 채워도 서버 폼 검증을 통과해야 합니다. 내용을 확인하고 적용해야 하며, 실제 실행 전 날짜·수치·대상을 검토합니다. 새 운동의 열량은 미분석으로 저장합니다. 한 번에 여러 변경이나 모호한 요청은 한 가지씩 구체화합니다.

## 접근·저장 보호

- 모든 요청은 로그인 계정 기준이며 CSRF 보호를 유지합니다. 임의의 사용자 ID·모델명·필드를 실행하지 않습니다.
- 사용자 소유 객체와 기존 Django Form으로 검증합니다.
- `AssistantChange`에 변경안·사용자·nonce·만료·원본 해시를 보관합니다. 승인 유효기간은 15분이며, 이후 기록·프로필이 변경되면 다시 제안받아야 합니다.
- 조건부 상태 갱신과 트랜잭션으로 중복 적용·일부 저장을 막습니다.
- 삭제도 먼저 미리보기를 제공하고, 적용 전 되돌릴 수 없음을 표시합니다.
- 비밀번호·인증 코드·토큰·복구 이메일 등은 AI로 설정하지 않습니다. 해당 보안 요청은 기존 설정 화면으로 안내하며 비밀정보를 대화에 입력하지 않습니다.
- Google 데이터는 읽기 전용입니다. 일정 작성·권한 승인·연결 강제 변경이나 관리자 작업은 지원하지 않습니다.
- 만료는 승인 가능 시간이며 자동 삭제 완료를 뜻하지 않습니다. 개인정보 보관 정책의 실제 삭제 운영은 별도 관리합니다.

## 배포

이번 변경에는 `0012_assistant_change` 마이그레이션이 포함됩니다. 운영 DB를 먼저 백업한 뒤 다음을 실행합니다.

```bash
cd ~/ai-health-trainer
git pull --ff-only
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart ai-health-trainer
sudo systemctl is-active ai-health-trainer
```

실제 AI·Google 응답은 운영 환경에서 별도 확인해야 합니다. 개발 검증은 모의 AI 및 임시 DB를 사용합니다.

## AI 오류 확인

상담 오류 화면의 `오류 확인 번호`는 서버 로그의 `request_id`와 연결됩니다. 공통 AI 호출 로그에는 기능·모델·오류 분류·외부 HTTP 상태·예외 클래스·시도 횟수·재시도 여부만 남깁니다. API 키, 사용자 질문, 응답 내용, 외부 예외 원문은 기록하지 않습니다.

```bash
sudo journalctl -u ai-health-trainer --since "10 minutes ago" --no-pager | grep -E 'Gemini failure|Chat processing failed'
```

`category=rate_limit`은 요청 한도·할당량, `authentication`은 인증·권한, `model`은 모델 미발견, `request`는 요청 형식, `timeout`은 시간 초과, `overload`는 일시적 서비스 장애입니다. 실제 외부 요청은 `http_status`와 `exception`을 함께 확인합니다. `attempt=0`은 설정 확인·대기 제한 또는 호출 준비 단계로 외부 응답이 없을 수 있습니다.

실패한 질문은 입력란에 복구되고 다시 시도 버튼이 표시됩니다. 서버가 대기 시간을 지정한 경우 해당 시간 동안 재전송을 막습니다. `google-genai==2.34.0` SDK를 사용합니다.

### 예비 모델과 대기 시간

- 주 모델은 기존 기능별 설정을 유지합니다. 429·404·503·504에는 같은 모델 반복보다 예비 모델 전환을 우선합니다. 인증·권한·요청 형식 오류는 즉시 안내합니다.
- 기본 상담 순서: `gemini-3.6-flash` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3-flash-preview` → `gemini-2.5-flash-lite`. API ID는 사용자가 확인한 목록을 기준으로 합니다. 계정의 실제 사용 권한은 별도 확인이 필요합니다.
- `GEMINI_FALLBACK_MODELS`로 예비 목록을 지정합니다. 명시적인 빈 값은 전환 비활성화입니다. 중복·`models/` 접두어를 제거하며 전체 후보는 최대 5개입니다. 주간 계획 등 기능별 주 모델 설정이 다르면 그 모델부터 시작합니다.
- 모델별 쿨다운은 429 기본 60초, 예외에 일일 한도 표시가 있으면 1,800초, 404는 3,600초, 과부하·시간 초과는 15초입니다. 일일 한도 구분은 응답 문구 기반이므로 정보가 부족하면 기본 60초입니다. 30분 후 한도가 복구됨을 보장하는 것은 아닙니다. 대기 중인 모델은 다음 요청에서 건너뜁니다.
- `AI_TIMEOUT_SECONDS` 기본 15초, 최대 20초입니다. 기존 `.env`에 25나 45가 있어도 20초로 제한합니다.
- `AI_TOTAL_TIMEOUT_SECONDS` 기본 45초, 최대 55초입니다. `AI_TOTAL_BUDGET_SECONDS`도 별칭으로 지원하며 두 값이 있으면 전자를 우선합니다. 다음 호출의 timeout은 남은 전체 예산 이하이며, SDK 호출·네트워크 정리 시간 때문에 실제 벽시계 시간에 소폭 차이가 있을 수 있습니다. 여러 `generate`를 호출하는 복합 작업은 호출마다 예산이 별도로 적용됩니다. 시간이 소진되면 다섯 번째 모델까지 도달하지 않을 수 있습니다.
- 마지막 모델에서만 `AI_TRANSIENT_RETRIES`에 따른 최대 1회 재시도를 허용하며 전체 시간 예산을 공유합니다. 예비 호출에도 사용량·비용이 발생할 수 있습니다.
- 캐시는 사용자·기능·실제 모델·입력별로 분리하고 기존 잠금·보안 로그를 유지합니다.
- 상담 문맥은 기존처럼 최근 7일 실제 기록, 오늘의 최근 10개 메시지(메시지당 최대 1,000자)로 제한합니다.

기존 운영 `.env`에는 새 기본값이 자동으로 복사되지 않습니다. 아래는 선택적으로 추가할 설정이며 비밀값은 없습니다.

```dotenv
GEMINI_FALLBACK_MODELS=gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3-flash-preview,gemini-2.5-flash-lite
AI_TIMEOUT_SECONDS=15
AI_TOTAL_TIMEOUT_SECONDS=45
AI_TRANSIENT_RETRIES=1
```


### Google GenAI SDK 배포

텍스트 상담·이미지 분석·JSON 생성·주간 리포트 모두 `from google import genai`와 `Client.models.generate_content`로 전환했습니다. HTTP timeout은 밀리초로 변환하고 SDK 자체 재시도는 총 1회 시도(추가 재시도 없음)로 설정합니다. 기존 프리뷰 모델 호환을 위해 API 버전은 `v1beta`로 고정합니다. 요청 종료 시 HTTP 클라이언트를 닫습니다.

```bash
cd ~/ai-health-trainer
git pull --ff-only
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python manage.py check
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart ai-health-trainer
sudo systemctl is-active ai-health-trainer
```

구버전 SDK를 먼저 삭제할 필요는 없습니다. 새 의존성을 설치하고 확인한 후, 다른 코드에서 사용하지 않는다면 `.venv/bin/python -m pip uninstall google-generativeai`로 선택적으로 제거할 수 있습니다. 서버에 pip가 없다면 기존 설치 도구 또는 시스템 관리 절차로 pip를 먼저 복구합니다. SDK 교체만으로 과부하·할당량 제한이 해결되거나 응답 속도가 개선된다고 보장하지 않습니다.

로컬 SDK 교체 점검에서 기존 ReportLab 5.1.1이 Pillow 13 이상을 요구하지만 프로젝트는 Pillow 12.3.0을 고정한 충돌이 확인되었습니다. 이 두 패키지는 이번 SDK 변경에서 업그레이드하지 않았습니다. 전체 requirements 설치가 이 충돌로 실패하면 SDK만 우선 설치하는 명령은 다음과 같습니다. 이 명령은 기존 PDF 의존성 충돌 자체를 해결하지는 않습니다.

```bash
.venv/bin/python -m pip install google-genai==2.34.0 httpx==0.28.1 -c constraints.txt
```
