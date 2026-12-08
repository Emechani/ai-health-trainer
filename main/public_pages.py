"""로그인이나 개인 기록 조회 없이 제공하는 서비스 소개와 개인정보 안내."""
from django.shortcuts import render
from django.views.decorators.http import require_safe


@require_safe
def service_intro(request):
    return render(request, 'main/service_intro.html')


@require_safe
def privacy_policy(request):
    return render(request, 'main/privacy_policy.html')
