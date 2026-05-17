# Web Starter

FastAPI와 Vanilla JavaScript ES Modules로 구성한 단일 서버 기반 SPA입니다.

## 개발 서버 실행

이 프로젝트는 FastAPI가 API, 정적 파일, SPA fallback을 함께 제공합니다.
Live Server `5500`이 아니라 FastAPI 서버 `8000`으로 접속해야 `/signup`,
`/login`, `/verify-email`, `/reset-password` 같은 History API 경로가 새로고침에도
정상 동작합니다.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload
```

접속 주소:

```text
http://127.0.0.1:8000/
http://127.0.0.1:8000/signup
http://127.0.0.1:8000/login
```

## 현재 기능

- 회원가입
- 이메일 인증
- 로그인
- 로그아웃
- 비밀번호 변경
- 비밀번호 재설정
- HttpOnly 쿠키 기반 인증
- CSRF double-submit token 검증
- 인증 API rate limit
- History API 기반 SPA 라우팅
- SQLite 기반 사용자 저장

## 이메일 발송

개발 환경에서 `SMTP_HOST`가 비어 있으면 인증/재설정 링크는 로그로 출력됩니다.
운영 환경에서는 실제 이메일 발송이 필요하므로 다음 값을 설정해야 합니다.

```text
EMAIL_FROM=noreply@example.com
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=...
SMTP_PASSWORD=...
SMTP_USE_TLS=true
```

## 운영 보안 설정

`APP_ENV=production`에서는 다음 설정이 강제됩니다.

- `SECRET_KEY`: 기본값 사용 금지
- `DATABASE_URL`: 기본 SQLite 개발 경로 사용 금지
- `COOKIE_SECURE=true`
- `FORCE_HTTPS=true`
- `APP_BASE_URL=https://...`
- `TRUSTED_HOSTS`: 명시적인 호스트만 허용
- `SMTP_HOST`, `EMAIL_FROM`: 실제 이메일 발송 설정 필요
- `CORS_ORIGINS`: wildcard `*` 금지

Reverse proxy 뒤에서 실행할 때는 uvicorn에 proxy header 옵션을 명시하세요.

```powershell
uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips="127.0.0.1"
```

프록시 서버에서는 HTTPS 종료, `X-Forwarded-Proto`, `X-Forwarded-For`,
`Host` 헤더 전달이 올바르게 설정되어야 합니다.

## 테스트

```powershell
cd backend
pytest
```

테스트는 in-memory SQLite를 사용하므로 개발 DB 파일을 변경하지 않습니다.
