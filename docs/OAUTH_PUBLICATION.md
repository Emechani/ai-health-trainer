# Google OAuth 앱 게시 준비

## 공개 페이지

- 서비스 소개: `https://35-212-154-179.sslip.io/about/`
- 개인정보처리방침: `https://35-212-154-179.sslip.io/privacy/`
- 공개 문의·삭제 요청 이메일: `hyechan8061@gmail.com`
- 보관 기준: 각 정보의 수집일로부터 최대 3개월 이내

소개·방침 페이지는 로그인 없이 제공됩니다. 기존 `/` 대시보드와 개인 기록은 로그인 보호를 유지합니다. Google 브랜딩의 홈페이지에는 대시보드 대신 `/about/`을 지정합니다.

## 실제 운영과 일치시킨 뒤 게시

보관 기간을 문서에 적는 것만으로 기존 데이터가 자동 삭제되지는 않습니다. 현재 프로젝트에는 3개월 자동 삭제 작업이 없습니다. 이번 페이지 추가는 데이터 삭제나 스케줄 등록을 수행하지 않습니다.

프로덕션 게시 전에 운영자는 다음 절차를 준비하고 실행해야 합니다.

1. 계정·프로필·건강 기록·사진·상담·생성 결과·Google 토큰·로그·백업의 보관 범위를 확인합니다.
2. 각 정보의 수집 시점을 확인하고 최대 3개월을 넘기지 않도록 삭제 일정을 운영합니다. 측정 날짜가 수집일과 같은 것으로 간주하지 않습니다. 현재 일부 모델은 수집 시각을 별도 저장하지 않으므로 이를 고려한 운영 또는 기능 보완이 필요합니다.
3. 삭제 요청 시 본인을 확인하고 요청 범위의 DB 기록·사진·토큰·관련 백업을 함께 정리합니다. 비밀번호나 인증 토큰을 요청자에게 요구하지 않습니다.
4. 오래된 데이터 삭제는 대상과 영향을 검토하고 별도 승인 후 실행합니다. 기존 DB를 초기화하지 않습니다.
5. Google Health 등에서 가져온 정보가 Gemini 요청에 포함되는 현재 동작을 검토하고, 사용 중인 Gemini API 이용 조건·데이터 사용 설정이 개인정보처리방침과 Google Limited Use 요건을 충족하는지 확인합니다.

특히 Gemini API의 Unpaid Services 약관은 민감·기밀·개인정보를 제출하지 않도록 명시합니다. Google 사용자 데이터를 분석하는 서비스의 공개 전에는 Gemini API를 호출하는 **해당 API 키의 Cloud 프로젝트**에 활성 결제 계정이 연결되어 Paid Services 조건이 적용되는지 확인해야 합니다. VM이 유료로 실행 중이라는 사실만으로 다른 프로젝트의 API 키까지 같은 조건이라고 판단하지 않습니다. 현재 작업에서는 결제 설정을 확인하거나 변경하지 않았습니다.

Google 검증 통과나 법적 적합성을 페이지 추가만으로 보장하지 않습니다. 방침의 보관·삭제·외부 처리 설명을 실제 운영과 일치시킨 뒤 공개 운영에 사용합니다.

## 배포와 Google 설정

코드를 GitHub에 올린 뒤 서버에서:

```bash
cd ~/ai-health-trainer
git pull --ff-only
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart ai-health-trainer
```

새 시크릿 창에서 `/about/`과 `/privacy/`가 로그인 없이 열리는지 확인합니다. 페이지 추가에는 DB Migration이 필요하지 않습니다.

Google Auth Platform의 브랜딩에 소개·개인정보처리방침 주소를 등록하고 저장합니다. 실제 화면의 남은 필수 항목을 확인한 뒤 대상 페이지의 앱 게시를 진행합니다. 게시와 Google의 브랜드·데이터 접근 검증은 별도 절차입니다.

정식 검증에는 승인된 최상위 비공개 도메인의 소유권 확인이 요구됩니다. 현재 등록된 `sslip.io`는 이 프로젝트가 소유한 도메인으로 확인된 것이 아닙니다. Google이 이를 검증 조건으로 요구하면 소유권을 확인할 수 있는 도메인을 준비해야 합니다. 도메인 구매·DNS 변경·OAuth 리디렉션 주소 변경은 별도 결정 없이 수행하지 않습니다.

참고:

- https://developers.google.com/identity/protocols/oauth2/production-readiness/brand-verification
- https://support.google.com/cloud/answer/15549945
- https://ai.google.dev/gemini-api/terms
