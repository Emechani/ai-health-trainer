# PWA 설치형 웹앱

기존 Django 화면을 재사용합니다. `/install/`에서 브라우저별 설치 방법을 안내하고, 설치 버튼을 항상 표시합니다. 지원 브라우저에서는 설치 창을 열고, 그 외에는 브라우저별 설치 방법으로 이동합니다. 내 정보와 로그인 화면에서 설치 안내에 접근할 수 있습니다.

- `/manifest.webmanifest`: 앱 이름, 시작 주소, 독립 실행 모드와 아이콘
- `/service-worker.js`: 루트 범위 서비스 워커, 변경 확인을 위한 no-cache 헤더
- `/offline/`: 개인 데이터가 없는 공개 연결 끊김 안내
- `/app-icons/<filename>`: 허용된 공개 아이콘 네 개만 제공하며, 정적 파일 수집 누락과 독립적으로 아이콘을 제공합니다.
- 아이콘: AI 워드마크 기반 PNG 192/512, maskable 512, Apple 180

서비스 워커는 오프라인 안내 한 페이지만 저장합니다. 개인 HTML, API 응답, 사진, OAuth 토큰을 캐시하지 않습니다. POST·API·Google 인증 경로·관리 화면은 서비스 워커에서 처리하지 않습니다. HTTP 오류 응답을 오프라인 화면으로 숨기지 않습니다. 이전 캐시 삭제는 이 앱 전용 접두사로 제한합니다.

## 서버 반영

```bash
cd ~/ai-health-trainer
git pull --ff-only
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart ai-health-trainer
sudo systemctl is-active ai-health-trainer
```

DB 변경과 새 라이브러리 설치는 없습니다. HTTPS(개발은 localhost)에서 접속해야 하며, 도메인이 바뀌면 새 주소에서 다시 설치해야 합니다. 브라우저 정책·이미 설치한 상태·앱 내 브라우저 여부에 따라 자동 설치 창은 열리지 않을 수 있습니다. 이 경우 버튼에서 브라우저별 방법을 안내합니다.

## 배포 후 기기 확인 항목 (실기기 검증 별도)

1. HTTPS `/install/`에서 아이콘과 설치 안내를 확인합니다.
2. 개발자 도구 Application에서 manifest 및 루트 서비스 워커 등록을 확인합니다.
3. Android Chrome에서 앱 설치 후 아이콘·독립 실행·로그인·기록 조회를 확인합니다.
4. iPhone Safari 공유 메뉴에서 홈 화면에 추가 후 실행합니다.
5. 설치 후 한 번 온라인 방문하고, 오프라인에서 페이지 이동 시 안내가 표시되는지 확인합니다.
6. Application의 Cache Storage에 공개 `/offline/` 외 개인 응답이 없는지 확인합니다.
7. 연결 복구 후 다시 시도하고 기존 기록·Google 인증·PDF 다운로드를 확인합니다.

오프라인 기록 작성, 푸시 알림, 백그라운드 걸음 수 수집, 앱 스토어 출시는 포함하지 않습니다. 설치는 Google OAuth 게시·검증을 대체하지 않습니다. 본 구현의 실기기 설치 결과는 별도 확인해야 합니다.

참고: https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable
