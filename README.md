# AI헬스 트레이너

**다이어트 맞춤 식단 및 개인화 운동 추천 AI 시스템**

식사·운동·체중 기록부터 AI 주간 계획과 건강 리포트까지, 하나의 흐름으로 관리하는 Django 웹 애플리케이션입니다. 학교 프로젝트로 개발했으며 **PC · 모바일 · PWA 설치형 웹앱**을 지원합니다.

[GitHub 저장소](https://github.com/Emechani/ai-health-trainer) · [PWA 안내](docs/PWA.md) · [운영 문서](docs/DEPLOYMENT.md)

## 목차

- [주요 기능](#주요-기능)
- [사용 흐름](#사용-흐름)
- [앱 설치](#앱-설치)
- [기술 구성](#기술-구성)
- [로컬 개발 시작](#로컬-개발-시작)
- [프로젝트 구조](#프로젝트-구조)
- [데이터와 개인정보](#데이터와-개인정보)
- [테스트와 운영](#테스트와-운영)
- [알려진 제약](#알려진-제약)
- [관련 문서](#관련-문서)

## 주요 기능

| 기능 | 할 수 있는 일 |
| --- | --- |
| 계정·프로필 | 회원가입·로그인·계정 복구, 체중 목표와 운동 습관 설정 |
| 식사·영양 기록 | 음식 사진·설명으로 기록하고 열량·탄수화물·단백질·지방 추정 |
| 운동·체중 기록 | 운동 시간·거리·걸음 수와 날짜별 체중 저장·수정·삭제 |
| 목표 실천 | 요일별 운동·휴식·식사 계획 생성, 홈에서 오늘 할 일 확인 |
| AI 트레이너 | 주요 화면의 공통 대화 패널, 기록·일정 조회, 기록·설정 변경안 확인·적용 |
| 달력·Google 연동 | 날짜별 기록·Calendar 일정 조회, Health 걸음 수 동기화 |
| 주간 리포트 | 활동·영양·체중 요약, 그래프·AI 코멘트와 PDF 다운로드 |
| 화면 설정 | 모바일 하단 메뉴, 프로필 색상, 라이트·다크·기기 설정 |
| PWA | 홈 화면 아이콘, 독립 실행 모드와 연결 끊김 안내 |

> 운동과 식단은 **목표 실천의 주간 계획**에서 함께 관리합니다. 일반 상담은 기록을 변경하지 않습니다. **수정하기** 모드에서 운동·식사·체중 기록, 목표·프로필·운동 습관·음식 조건 등의 변경안을 확인하고 직접 적용합니다. 특정 날짜 기록·Google 일정·연결 상태 조회도 지원합니다. [대화 작업 안내](docs/ASSISTANT.md)를 참고하세요.

## 사용 흐름

1. **나의 기준 설정** — 회원가입 후 현재·목표 체중과 운동 습관을 입력합니다.
2. **하루 기록** — 식사·운동·체중을 기록하고 필요한 Google 서비스를 연결합니다.
3. **이번 주 계획 생성** — 음식 선호·알레르기·제한 조건을 확인하고 목표를 생성합니다.
4. **실천·상담** — 홈과 달력에서 오늘 할 일을 확인하고 AI 트레이너와 상담합니다.
5. **한 주 돌아보기** — 주간 건강 리포트를 확인하고 PDF로 저장합니다.

## 앱 설치

서비스의 **내 정보 → 앱 설치 안내**에서 시작합니다. 기존 서버와 계정을 사용하는 PWA 방식입니다.

| 기기 | 설치 방법 |
| --- | --- |
| Android | Chrome·삼성 인터넷 메뉴의 **앱 설치 / 홈 화면에 추가** |
| iPhone·iPad | Safari의 **공유 → 홈 화면에 추가** |
| PC | Chrome·Edge의 주소창 설치 아이콘 또는 앱 설치 메뉴 |

안내 페이지의 **앱 설치** 버튼을 누르면 지원 브라우저에서는 설치 창을 열고, 자동 설치가 지원되지 않는 경우 브라우저별 설치 방법으로 이동합니다. 앱 안의 브라우저에서는 Chrome·Safari로 다시 열어 주세요.

**기록과 AI 기능에는 인터넷 연결이 필요합니다.** 연결이 끊기면 공개 안내 화면만 표시하며, 개인 기록·사진·API 응답을 오프라인 캐시에 저장하지 않습니다.

<details>
<summary>설치 범위와 기기별 확인 사항</summary>

- HTTPS가 필요하며, 로컬 개발은 `localhost` 또는 `127.0.0.1`에서 확인합니다.
- 설치된 앱과 브라우저의 로그인 상태가 다르면 기존 계정으로 다시 로그인합니다.
- 오프라인 기록 작성, 푸시 알림, 백그라운드 걸음 수 수집과 앱 스토어 출시는 포함하지 않습니다.
- 설치 기능이 Google 계정 동의·검증 절차를 대신하지 않습니다.
- 기기별 설치·독립 실행·연결 복구는 별도 확인이 필요합니다. [PWA 확인 항목](docs/PWA.md)을 참고하세요.

</details>

## 기술 구성

| 구분 | 사용 기술 |
| --- | --- |
| 백엔드 | Python, Django |
| 프론트엔드 | Django Templates, HTML, CSS, JavaScript, Web App Manifest, Service Worker |
| 데이터베이스 | SQLite, Django ORM |
| AI | Google Gemini API — 텍스트 상담·계획 생성·음식 이미지 분석 |
| 외부 연동 | Google OAuth, Google Health, Google Calendar API |
| 이메일 | SMTP를 통한 계정 복구 메일 발송 |
| PDF | ReportLab, 한글 글꼴 포함 |
| 운영 환경 | Google Cloud Compute Engine, Ubuntu, Nginx, Waitress, systemd |

Gemini는 외부 API를 이용합니다. 이 프로젝트에서 별도의 AI 모델을 직접 학습한 것은 아닙니다.

## 로컬 개발 시작

**개발 기준: Windows · CPython 3.14.6**

기존 PC의 가상환경을 복사하지 않고 새로 생성합니다.

### 1. 가상환경과 의존성 설치

```powershell
cd C:\작업폴더\my_django_project
py -3.14 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pip check
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item .env.example .env
}
```

`Copy-Item`은 **새 PC에 .env가 없는 경우에만** 실행하세요. 기존 프로젝트의 실제 `.env`를 덮어쓰지 마세요. `.env`에 실제 키는 본인이 입력하며 채팅·Git·로그에 공유하지 않습니다.

### 2. 환경변수 설정

생성된 `.env`에 사용할 기능의 설정을 입력합니다. API 키 없이도 일반 기록을 사용할 수 있으며 AI·Google 연동·메일은 각각 설정이 필요합니다.

<details>
<summary>환경변수 목록 보기</summary>

- `GEMINI_API_KEY`: 실제 API 키. 미설정이어도 일반 기록은 사용할 수 있습니다.
- `GOOGLE_ACTIVITY_PROVIDER`: Health를 사용하려면 `google_health`.
- `WEEKLY_GOAL_MODEL`: 주간 계획 생성 모델. 비워 두면 코드의 기본값을 사용합니다.
- `AI_CHAT_MODEL`: 상담용 모델. 나머지 기능별 모델 설정도 비어 있으면 코드 기본값을 사용합니다.
- `AI_TIMEOUT_SECONDS`, `AI_TRANSIENT_RETRIES`: 요청당 제한 시간과 일시 오류의 추가 재시도 횟수. 현재 코드 기본값은 25초·1회이며 제한 시간 증가는 응답 속도 향상을 뜻하지 않습니다.
- `GOOGLE_HEALTH_CLIENT_SECRETS_FILE`, `GOOGLE_CLIENT_SECRETS_FILE`: 기능별 OAuth 클라이언트 JSON 경로.
- `GOOGLE_TOKEN_DIR`: 사용자별 Google 인증 토큰 저장 폴더.
- `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_DEFAULT_FROM_EMAIL`: 이메일 기반 계정 복구를 위한 SMTP 설정. 계정에 등록된 복구 이메일도 필요합니다.
- `DJANGO_DB_PATH`, `DJANGO_MEDIA_ROOT`: DB와 업로드 파일의 저장 위치.
- `DJANGO_ENV`, `DJANGO_SECRET_KEY`: 실행 환경과 Django 비밀키. 운영에서는 별도의 비밀키를 설정합니다.

</details>

### 3. DB 준비 및 실행

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver
```

브라우저에서 `http://127.0.0.1:8000/`에 접속합니다. 새 DB에는 기존 서버의 계정·기록이 포함되지 않으므로 회원가입 후 사용합니다.

**기존 데이터를 옮기는 경우 빈 DB로 시작하지 말고**, 먼저 [백업·복구 절차](docs/BACKUP.md)를 따라 DB·업로드를 복구하고 백업 후 마이그레이션 상태를 확인하세요.

<details>
<summary>Google 인증과 개발용 비밀키 관리</summary>

Google OAuth 클라이언트 JSON은 별도의 안전한 방법으로 전달하거나 새 PC에서 다시 설정합니다. 기존 사용자 토큰을 소스 압축 파일에 포함하지 않습니다. 다른 PC에서는 재인증을 권장합니다. Health와 Calendar는 각 버튼에서 별도로 승인합니다. 로컬 콜백은 `http://127.0.0.1:8000/google-fit/callback/`입니다.

로컬 개발에서 `DJANGO_SECRET_KEY`를 별도로 지정하지 않으면 첫 실행 시 Git 제외 파일 `.django-dev-secret`에 개발용 Django 키를 보관합니다. 운영에서는 별도의 비밀키를 사용합니다.

</details>

<details>
<summary>가상환경 생성이 권한 문제로 실패할 때</summary>

백신·관리 정책·임시 폴더 접근 권한을 확인하세요. 보안 설정을 끄지 마세요. 대안으로 공식 설치한 uv를 사용할 수 있습니다.

```powershell
uv venv --python 3.14 venv
uv pip install --python .\venv\Scripts\python.exe -r requirements.txt
```

uv는 선택적인 설치 도구이며 앱 실행 의존성이 아닙니다.

</details>

## 프로젝트 구조

```text
config/       Django 설정과 공통 URL
main/         홈·공개 안내, Google 연동, PWA 설정·아이콘·서비스 워커, 공통 스타일
users/        회원가입·계정 복구, 프로필·운동 습관·체중 기록
records/      식사·운동 기록, 달력·AI 상담, 목표 실천, 주간 리포트·PDF
ai_engine/    Gemini 호출·오류·요청 관리
templates/    공통 화면 요소와 인증 화면
scripts/      배포·백업 등 운영 보조 도구
docs/         운영 설정·배포·백업 문서
```

## 데이터와 개인정보

### 기록과 AI의 해석 기준

- 실제 저장된 사용자 기록을 참고하며, 미기록을 미실천·0 섭취·영양 결핍으로 단정하지 않습니다.
- 주간 리포트의 걸음 수는 Google Health·이전 Google Fit·수동 기록의 날짜별 출처 집계 중 큰 값을 사용해 중복 합산을 피합니다.
- AI의 음식·열량·영양소 추정과 운동 제안은 참고 정보이며 의학적 진단·처방이 아닙니다.
- AI 주간 분석은 사용자가 요청할 때 생성해 저장합니다. PDF 다운로드는 AI를 추가 호출하지 않습니다.
- Google 연동은 읽기·조회 기능이며, Google Calendar에 일정을 자동 작성하는 기능은 포함하지 않습니다.

<details>
<summary>비밀정보와 개인정보 관리 원칙</summary>

소스 코드와 설정 예시를 공유하며, 다음 항목은 Git에서 제외하고 PC·서버의 별도 파일 또는 환경 변수로 관리합니다.

- `.env`와 실제 API 키·이메일 비밀번호·Django 비밀키
- Google OAuth 클라이언트 JSON과 사용자 인증 토큰
- 실제 사용자 DB, 업로드한 음식 사진, 백업 파일

실제 비밀값·계정 비밀번호·토큰을 README, 이슈, 스크린샷, 커밋에 넣지 않습니다. `.gitignore`는 과거 커밋의 파일까지 삭제하는 기능은 아니므로, 새 파일을 공개하기 전에도 커밋 내용을 확인해야 합니다.

개인정보처리방침에는 수집일로부터 **최대 3개월 이내 보관** 기준을 명시했습니다. 현재 자동 삭제 기능은 구현하지 않았으므로, 정책 문서와 실제 삭제 운영 절차를 구분하여 관리해야 합니다.

</details>

## 테스트와 운영

### 자동 테스트 실행

계정·권한, 기록 처리, Google 연동, AI 응답 처리, 계획 수정, 주간 리포트·PDF 관련 자동 테스트 코드를 포함합니다. 모의 응답을 활용한 테스트와 실제 서비스 연결 확인을 구분합니다. 아래는 실행 명령이며, 최신 커밋에서 모두 통과했다는 결과 표시는 아닙니다.

```powershell
.\venv\Scripts\python.exe manage.py test users records main ai_engine
```

PWA의 설치·브라우저별 화면·오프라인 안내는 [실기기 확인 항목](docs/PWA.md#배포-후-기기-확인-항목-실기기-검증-별도)에 따라 별도로 확인합니다.

<details>
<summary>기존 Google Cloud 서버에 변경 반영</summary>

GitHub 업로드가 성공한 뒤, 기존 서버의 SSH에서 다음 명령을 **한 줄씩** 실행합니다.

```bash
cd ~/ai-health-trainer
git pull --ff-only
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart ai-health-trainer
sudo systemctl is-active ai-health-trainer
```

마지막에 `active`가 나오면 서비스가 실행 중인 상태입니다. 화면·로그인·기능의 실제 동작은 별도로 확인합니다. PWA·CSS·JavaScript·아이콘 변경은 `collectstatic`으로 반영합니다. 의존성이나 DB 스키마가 변경된 배포는 백업 후 [운영 문서](docs/DEPLOYMENT.md)에 따라 추가 절차를 확인하세요. 중간 명령이 실패하면 다음 단계로 진행하지 않습니다.

</details>

<details>
<summary>의존성 파일과 SDK 유지보수</summary>

- `requirements.txt`: 소스에서 사용하는 직접 실행 의존성. Google API·OAuth·Gemini·Pillow·ReportLab 포함.
- `constraints.txt`: 현재 동작 환경의 간접 의존성 버전 고정. 함께 배포해야 합니다.
- `requirements-production.txt`: 기본 의존성 + Waitress + Redis 클라이언트 + WhiteNoise.

`google-genai==2.34.0` SDK를 사용합니다. 기존 5단계 모델 전환·시간 제한·쿨다운·보안 로그를 유지하며 SDK 내부 자동 재시도는 제한합니다.

</details>

## 알려진 제약

- AI 상담은 외부 모델의 지연·시간 초과·일시 오류로 실패할 수 있습니다. 앱 설치가 AI 응답 속도를 바꾸지는 않습니다.
- 주간 계획은 응답 형식·식단 항목·운동 가능 범위를 서버에서 검증하며, 조건에 맞지 않는 결과는 저장하지 않습니다.
- Google OAuth의 테스트·게시 상태와 요청 권한에 따라 연결 가능한 사용자가 제한될 수 있습니다. 앱 게시와 공식 검증 완료는 별개입니다. [공개 사용 준비](docs/OAUTH_PUBLICATION.md)를 참고하세요.
- 구현된 기능, 정적 검사와 실제 운영·실기기 동작 확인은 구분합니다. 최근 변경만으로 전체 자동 테스트 통과를 보장하지 않습니다.

## 관련 문서

- [AI 트레이너의 조회·변경 작업](docs/ASSISTANT.md)
- [PWA 설치와 실기기 확인](docs/PWA.md)
- [Google OAuth 공개 사용 준비](docs/OAUTH_PUBLICATION.md)
- [운영 설정과 배포 준비](docs/DEPLOYMENT.md)
- [백업·복구와 개인 파일 관리](docs/BACKUP.md)
- [Render 배포 참고](docs/RENDER.md)

`requirements.txt` 설치 성공이 운영 배포 완료를 뜻하지는 않습니다. 실제 도메인·HTTPS·서버·메일·공용 캐시·Google 운영 콜백을 준비해야 합니다.
