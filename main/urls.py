from django.urls import path
from . import views # 현재 폴더(.)의 views.py를 가져옴
from . import public_pages, pwa

urlpatterns = [
    path('app-icons/<str:filename>', pwa.icon, name='pwa_icon'),
    path('manifest.webmanifest', pwa.manifest, name='pwa_manifest'),
    path('service-worker.js', pwa.service_worker, name='pwa_service_worker'),
    path('offline/', pwa.offline, name='pwa_offline'),
    path('install/', pwa.install, name='pwa_install'),
    path('about/', public_pages.service_intro, name='service_intro'),
    path('privacy/', public_pages.privacy_policy, name='privacy_policy'),
    path('google-health/sync-steps/', views.sync_health_steps, name='sync_health_steps'),
    path('google-fit/connect/', views.google_fit_connect, name='google_fit_connect'),
    path('google-fit/callback/', views.google_fit_callback, name='google_fit_callback'),
    path('', views.home, name='home'), # 접속 기본 경로('')일 때 home 함수 실행
]
