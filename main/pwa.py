"""개인 데이터 조회 없이 제공하는 PWA 설정과 연결 끊김 안내."""
from pathlib import Path

from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_safe


@require_safe
def manifest(request):
    response = JsonResponse({
        'id': reverse('home'),
        'name': 'AI헬스 트레이너',
        'short_name': 'AI헬스 트레이너',
        'description': '식사·운동·체중 기록과 나의 주간 실천 계획',
        'lang': 'ko',
        'start_url': reverse('home'),
        'scope': reverse('home'),
        'display': 'standalone',
        'background_color': '#f6f7fb',
        'theme_color': '#192b41',
        'prefer_related_applications': False,
        'icons': [
            {'src': reverse('pwa_icon', kwargs={'filename': f'ai-icon-{size}.png'}), 'sizes': f'{size}x{size}',
             'type': 'image/png', 'purpose': 'any'}
            for size in (192, 512)
        ] + [{'src': reverse('pwa_icon', kwargs={'filename': 'ai-icon-maskable-512.png'}), 'sizes': '512x512',
              'type': 'image/png', 'purpose': 'maskable'}],
    }, content_type='application/manifest+json')
    response['Cache-Control'] = 'no-cache'
    return response


@require_safe
def service_worker(request):
    source = Path(__file__).parent / 'static' / 'main' / 'pwa' / 'service-worker.js'
    response = HttpResponse(source.read_text(encoding='utf-8'), content_type='application/javascript')
    response['Cache-Control'] = 'no-cache'
    response['Service-Worker-Allowed'] = '/'
    return response


@require_safe
def offline(request):
    response = render(request, 'main/offline.html')
    response['Cache-Control'] = 'public, max-age=3600'
    return response


@require_safe
def install(request):
    return render(request, 'main/install.html')


@require_safe
def icon(request, filename):
    # 공개 앱 아이콘만 허용하며 임의 파일 경로로 접근하지 못하게 합니다.
    allowed = {'ai-icon-192.png', 'ai-icon-512.png',
               'ai-icon-maskable-512.png', 'ai-apple-touch-icon.png'}
    if filename not in allowed:
        raise Http404
    source = Path(__file__).parent / 'static' / 'main' / 'pwa' / filename
    response = FileResponse(source.open('rb'), content_type='image/png')
    response['Cache-Control'] = 'public, max-age=3600'
    return response
