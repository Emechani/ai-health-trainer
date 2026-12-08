"""개인 데이터 조회 없이 제공하는 PWA 설정과 연결 끊김 안내."""
from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.http import require_safe


@require_safe
def manifest(request):
    response = JsonResponse({
        'id': reverse('home'),
        'name': 'Health Overview',
        'short_name': 'Health Overview',
        'description': '식사·운동·체중 기록과 나의 주간 실천 계획',
        'lang': 'ko',
        'start_url': reverse('home'),
        'scope': reverse('home'),
        'display': 'standalone',
        'background_color': '#f6f7fb',
        'theme_color': '#192b41',
        'prefer_related_applications': False,
        'icons': [
            {'src': static(f'main/pwa/icon-{size}.png'), 'sizes': f'{size}x{size}',
             'type': 'image/png', 'purpose': 'any'}
            for size in (192, 512)
        ] + [{'src': static('main/pwa/icon-maskable-512.png'), 'sizes': '512x512',
              'type': 'image/png', 'purpose': 'maskable'}],
    }, content_type='application/manifest+json')
    response['Cache-Control'] = 'public, max-age=3600'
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
