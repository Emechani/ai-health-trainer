from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from google.genai import errors

from .client import AIError, candidate_models, generate, model_for, provider_error


@override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
                                     'LOCATION': 'ai-client-isolated-tests'}})
class AIClientSafetyTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        env = patch.dict('os.environ', {'GEMINI_API_KEY': 'test-only', 'AI_TRANSIENT_RETRIES': '0',
            'AI_TIMEOUT_SECONDS': '18', 'AI_TOTAL_TIMEOUT_SECONDS': '40', 'GEMINI_FALLBACK_MODELS': '',
            'AI_CHAT_MODEL': '', 'WEEKLY_GOAL_MODEL': '', 'GEMINI_MODEL': ''})
        env.start()
        self.addCleanup(env.stop)
        self.sdk = Mock()
        self.sdk.Client.return_value.models.generate_content.return_value.text = '안내'
        self.user = SimpleNamespace(pk=1)

    def test_models_and_timeout_are_centralized(self):
        self.assertEqual(model_for('weekly_goal'), 'gemini-3.5-flash-lite')
        self.assertEqual(model_for('chat'), 'gemini-3.6-flash')
        generate(self.user, 'chat', '질문', self.sdk)
        config = self.sdk.Client.return_value.models.generate_content.call_args.kwargs['config']
        self.assertEqual(config.http_options.timeout, 18000)
        self.assertEqual(config.http_options.retry_options.attempts, 1)
        self.sdk.Client.return_value.close.assert_called_once()

    def test_concurrent_user_feature_is_blocked(self):
        cache.add('ai:lock:1:chat', 'other-request', timeout=120)
        with self.assertRaises(AIError) as caught:
            generate(self.user, 'chat', '질문', self.sdk)
        self.assertEqual(caught.exception.code, 'busy')
        self.sdk.Client.assert_not_called()
        self.assertEqual(cache.get('ai:lock:1:chat'), 'other-request')

    def test_rate_limit_blocks_same_model_without_leaking_error(self):
        self.sdk.Client.return_value.models.generate_content.side_effect = errors.ClientError(429, {'message':'secret-error'})
        for user in [self.user, SimpleNamespace(pk=2)]:
            with self.assertRaises(AIError) as caught:
                generate(user, 'chat', '질문', self.sdk)
            self.assertEqual(caught.exception.code, 'rate_limit')
            self.assertNotIn('secret-error', str(caught.exception))
        self.assertEqual(self.sdk.Client.return_value.models.generate_content.call_count, 1)

    def test_cached_feedback_is_separated_by_user(self):
        generate(self.user, 'feedback', '요약', self.sdk, cache_seconds=60)
        generate(self.user, 'feedback', '요약', self.sdk, cache_seconds=60)
        generate(SimpleNamespace(pk=2), 'feedback', '요약', self.sdk, cache_seconds=60)
        self.assertEqual(self.sdk.Client.return_value.models.generate_content.call_count, 2)

    def test_only_one_transient_retry_and_final_lock_release(self):
        self.sdk.Client.return_value.models.generate_content.side_effect = [errors.ServerError(503, {'message':'busy'}), SimpleNamespace(text='성공')]
        with patch.dict('os.environ', {'AI_TRANSIENT_RETRIES': '1'}), patch('ai_engine.client.time.sleep') as sleep:
            self.assertEqual(generate(self.user, 'chat', '질문', self.sdk).text, '성공')
        sleep.assert_called_once()
        self.assertEqual(self.sdk.Client.return_value.models.generate_content.call_count, 2)
        self.assertIsNone(cache.get('ai:lock:1:chat'))

    def test_empty_reply_is_not_cached_and_lock_is_released(self):
        self.sdk.Client.return_value.models.generate_content.return_value.text = ' '
        with self.assertRaises(AIError):
            generate(self.user, 'feedback', '요약', self.sdk, cache_seconds=60)
        self.assertIsNone(cache.get('ai:lock:1:feedback'))
        self.sdk.Client.return_value.models.generate_content.return_value.text = '성공'
        self.assertEqual(generate(self.user, 'feedback', '요약', self.sdk, cache_seconds=60).text, '성공')

    def test_overload_switches_model_and_skips_its_cooldown(self):
        primary, backup = Mock(), Mock()
        primary.generate_content.side_effect = errors.ServerError(503, {'message':'secret-error'})
        backup.generate_content.return_value.text = '예비 응답'
        self.sdk.Client.return_value.models.generate_content.side_effect = lambda **kwargs: (primary if kwargs['model'] == 'gemini-3.6-flash' else backup).generate_content()
        with patch.dict('os.environ', {'GEMINI_FALLBACK_MODELS': 'backup'}):
            self.assertEqual(generate(self.user, 'chat', '질문', self.sdk).text, '예비 응답')
            self.assertEqual(generate(self.user, 'chat', '질문2', self.sdk).text, '예비 응답')
        self.assertEqual(primary.generate_content.call_count, 1)
        self.assertEqual(backup.generate_content.call_count, 2)
        self.assertIsNone(cache.get('ai:lock:1:chat'))

    def test_rate_limit_switches_model(self):
        self.sdk.Client.return_value.models.generate_content.side_effect = [errors.ClientError(429, {'message':'secret-error'}), SimpleNamespace(text='예비')]
        with patch.dict('os.environ', {'GEMINI_FALLBACK_MODELS': 'backup'}):
            self.assertEqual(generate(self.user, 'chat', '질문', self.sdk).text, '예비')
        self.assertEqual(self.sdk.Client.return_value.models.generate_content.call_count, 2)

    def test_daily_quota_has_longer_cooldown_without_exposing_exception(self):
        error = provider_error(errors.ClientError(429, {'message':'GenerateRequestsPerDay secret-data'}))
        self.assertEqual(error.retry_after, 1800)
        self.assertNotIn('secret-data', str(error))
        self.assertEqual(provider_error(errors.ClientError(429, {'message':'per minute'})).retry_after, 60)

    def test_five_models_in_order_and_missing_model_is_skipped(self):
        expected = ['gemini-3.6-flash', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite',
                    'gemini-3-flash-preview', 'gemini-2.5-flash-lite']
        fallbacks = ','.join(expected[1:])
        with patch.dict('os.environ', {'GEMINI_FALLBACK_MODELS': fallbacks}):
            self.assertEqual(candidate_models('chat'), expected)
            self.sdk.Client.return_value.models.generate_content.side_effect = [
                errors.ClientError(429, {'message':'PerDay'}), errors.ClientError(404, {'message':'missing'}), errors.ClientError(429, {'message':'RPM'}),
                errors.ServerError(503, {'message':'busy'}), SimpleNamespace(text='다섯 번째 성공')]
            self.assertEqual(generate(self.user, 'chat', '질문', self.sdk).text, '다섯 번째 성공')
            self.assertEqual([call.kwargs['model'] for call in self.sdk.Client.return_value.models.generate_content.call_args_list], expected)
            self.sdk.Client.return_value.models.generate_content.reset_mock()
            self.sdk.Client.return_value.models.generate_content.side_effect = None
            self.sdk.Client.return_value.models.generate_content.return_value.text = '다섯 번째 재사용'
            generate(self.user, 'chat', '질문2', self.sdk)
            self.assertEqual(self.sdk.Client.return_value.models.generate_content.call_args.kwargs['model'], expected[-1])
            self.sdk.Client.return_value.models.generate_content.assert_called_once()

    def test_fallback_uses_remaining_total_time_and_json_mode(self):
        self.sdk.Client.return_value.models.generate_content.side_effect = [errors.ServerError(503, {'message':'busy'}), SimpleNamespace(text='{}')]
        with patch.dict('os.environ', {'GEMINI_FALLBACK_MODELS': 'backup', 'AI_TOTAL_TIMEOUT_SECONDS': '20'}), \
                patch('ai_engine.client.time.monotonic', side_effect=[0, 0, 16, 17]):
            generate(self.user, 'chat', '질문', self.sdk, json_mode=True)
        options = self.sdk.Client.return_value.models.generate_content.call_args.kwargs
        self.assertEqual(options['config'].http_options.timeout, 3000)
        self.assertEqual(options['config'].response_mime_type, 'application/json')
