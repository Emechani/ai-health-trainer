"""정적 파일 배포 누락과 브라우저 설치 UI의 회귀를 확인합니다."""
from io import BytesIO
from pathlib import Path

from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from PIL import Image


class PWAAssetTests(SimpleTestCase):
    def test_manifest_icons_work_without_collected_static_files(self):
        directory = Path(__file__).parent / "__pwa_static_not_collected__"
        self.assertFalse(directory.exists())
        with override_settings(STATIC_ROOT=directory):
            response = self.client.get(reverse('pwa_manifest'))
            self.assertEqual(response.status_code, 200)
            manifest = response.json()
            self.assertEqual(manifest['name'], 'AI헬스 트레이너')
            self.assertEqual(manifest['id'], '/')
            self.assertEqual(manifest['display'], 'standalone')
            self.assertEqual(response['Content-Type'], 'application/manifest+json')
            for icon in manifest['icons']:
                with self.subTest(icon=icon['src']):
                    image_response = self.client.get(icon['src'])
                    self.assertEqual(image_response.status_code, 200)
                    self.assertEqual(image_response['Content-Type'], 'image/png')
                    self.assertFalse(image_response.cookies)
                    with Image.open(BytesIO(b''.join(image_response.streaming_content))) as image:
                        self.assertEqual(f'{image.width}x{image.height}', icon['sizes'])
                    image_response.close()

    def test_icon_endpoint_rejects_other_files_and_post(self):
        self.assertEqual(self.client.get(reverse('pwa_icon', kwargs={'filename': 'pwa.js'})).status_code, 404)
        self.assertEqual(self.client.get('/app-icons/../pwa.py').status_code, 404)
        self.assertEqual(self.client.post(reverse('pwa_icon', kwargs={'filename': 'ai-icon-192.png'})).status_code, 405)

    def test_apple_icon_uses_public_icon_endpoint(self):
        url = reverse('pwa_icon', kwargs={'filename': 'ai-apple-touch-icon.png'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        with Image.open(BytesIO(b''.join(response.streaming_content))) as image:
            self.assertEqual(image.size, (180, 180))
        response.close()
        self.assertContains(self.client.get(reverse('pwa_install')), url)

    def test_install_page_keeps_button_available(self):
        response = self.client.get(reverse('pwa_install'))
        self.assertContains(response, 'data-pwa-install aria-controls="pwa-install-methods"')
        self.assertNotContains(response, 'data-pwa-install hidden')
        self.assertContains(response, 'id="pwa-install-methods"')

    def test_public_account_pages_share_account_styles(self):
        for name in ('login', 'signup', 'find_username', 'password_reset',
                     'password_reset_done', 'password_reset_complete', 'username_recovery_done'):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'main/auth.css')
                self.assertContains(response, 'class="auth-mark"')
                self.assertNotContains(response, '나의 기록에서 시작하는')
