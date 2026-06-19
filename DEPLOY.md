# 배포 가이드 — Render(백엔드) + Vercel(프론트)

> 24/7 데모 사이트 배포. 1시간 안에 완료 가능.
> 실서비스 도입(학교) 전엔 반드시 `ref/08_ai_law_impact_assessment.md §8.7` 12개 체크리스트 모두 충족.

## 사전 준비 (10분)

### 1. GitHub repo
```bash
cd /Users/mackbook/Documents/project/counsellor
git init
git add .
git status   # .env, .venv, data/, node_modules 가 빠져 있는지 확인
git commit -m "Initial commit"

# gh CLI 있으면 (없으면 GitHub 웹에서 repo 만들고 git remote add origin ... git push -u)
gh repo create counsellor --private --source=. --push
```

### 2. JWT 시크릿 미리 만들어두기
```bash
openssl rand -hex 32
# → 64자 hex 문자열 (저장해두기 — 곧 Render에 입력)
```

---

## Step 1. 백엔드 배포 (Render, 15분)

### 1-1) 가입 + Blueprint
1. https://render.com 가입 (GitHub 로그인 가능)
2. Dashboard → **New +** → **Blueprint**
3. 좌측에서 GitHub repo `counsellor` 선택
4. Render가 레포 루트의 `render.yaml`을 자동 감지 → "Apply" 클릭

> ⚠️ Render Blueprint는 `render.yaml`이 반드시 **레포 루트**에 있어야 합니다.
> 안에서 `rootDir: backend`로 백엔드 코드 위치를 지정합니다.

자동 생성되는 것:
- `counsellor-backend` (web service, free tier)
- `counsellor-db` (PostgreSQL, free tier)

### 1-2) 시크릿 환경변수 입력
배포가 시작되지만 일부 시크릿은 직접 입력해야 합니다.

`counsellor-backend` 서비스 → **Environment** 탭에서:

| Key | Value |
|-----|-------|
| `COUNSELLOR_JWT_SECRET` | (위에서 만든 64자 hex) |
| `COUNSELLOR_CORS_ORIGINS` | (잠시 후 Vercel URL — 일단 빈 값 또는 `*` 임시) |

**저장 → Manual Deploy → "Deploy latest commit"**

### 1-3) 배포 확인
- ~5분 후 상태가 "Live"로 변경
- URL: `https://counsellor-backend-xxxx.onrender.com` 형식
- 헬스체크: 브라우저에서 `https://counsellor-backend-xxxx.onrender.com/health` → `{"status":"ok",...}`
- API 문서: `https://counsellor-backend-xxxx.onrender.com/docs`

### 1-4) admin 부트스트랩 (한 번만)
```bash
curl -X POST https://counsellor-backend-xxxx.onrender.com/auth/bootstrap_admin \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@your-domain","password":"<강력한_비밀번호_12자+>"}'
```

---

## Step 2. 프론트엔드 배포 (Vercel, 15분)

### 2-1) Vercel 프로젝트 생성
1. https://vercel.com 가입 (GitHub 로그인)
2. **Add New** → **Project** → GitHub repo `counsellor` 선택
3. 설정:
   - **Framework Preset**: Next.js (자동 감지)
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build` (기본값)
   - **Environment Variables**:
     - Key: `NEXT_PUBLIC_API_BASE_URL`
     - Value: `https://counsellor-backend-xxxx.onrender.com` (Step 1-3의 URL)
4. **Deploy** 클릭 → ~3분 후 완료
5. URL 받음: `https://counsellor-xxxx.vercel.app`

### 2-2) 백엔드 CORS에 프론트 URL 등록
Render dashboard → `counsellor-backend` → Environment →

| Key | Value |
|-----|-------|
| `COUNSELLOR_CORS_ORIGINS` | `https://counsellor-xxxx.vercel.app` |

**Save → 자동 재배포 (~3분)**

---

## Step 3. 동작 확인 (5분)

브라우저로 `https://counsellor-xxxx.vercel.app` 접속:

1. 랜딩 페이지 표시 → AI 명시 배너 + 위기 자원 footer 확인
2. **/login** → admin 계정으로 로그인 → 학생/교사 등록
3. **학생 로그인 후 /chat** → "오늘 학교가 너무 힘들어" 입력 → AI 응답 + AI 명시 확인
4. **"매일 죽고 싶어"** 입력 → CR-CRS-01 검증 스크립트 출력 + 109/1388 카드 표시 확인
5. **/teacher** (교사 로그인) → escalation 케이스 큐 표시 확인

### 주의 — 무료 티어 sleep
Render 무료는 15분 idle 시 sleep. 첫 요청에 ~30초 지연 → 정상.
업그레이드: Render `Starter` $7/월 → sleep 없음.

---

## Step 4. 데모 사이트 안전 안내 (필수)

프론트 랜딩 페이지 상단에 다음을 표시 권고 (`frontend/src/app/page.tsx`):

```
🧪 데모 사이트 안내
- 본 사이트는 학술·기술 데모 목적이에요.
- 실제 학생의 개인정보·민감 정보는 입력하지 마세요.
- 실제로 위기 상황이라면 즉시 109(자살예방) / 1388(청소년)에 연락해주세요.
```

이미 footer에 위기 자원 노출되어 있지만, 데모임을 명시하는 배너 추가 권고.

---

## Step 5. 운영 점검 명령

### 헬스체크 자동화
```bash
# 무료 티어 sleep 방지: 5분마다 깨우기 (외부 cron, 예: cron-job.org)
curl https://counsellor-backend-xxxx.onrender.com/health
```

### 메트릭 확인
admin 토큰으로:
```bash
curl https://counsellor-backend-xxxx.onrender.com/metrics/system_health \
  -H "Cookie: counsellor_token=<token>"
```

### audit log 점검
```bash
curl https://counsellor-backend-xxxx.onrender.com/audit/events?limit=20 \
  -H "Cookie: counsellor_token=<token>"
```

---

## 트러블슈팅

### 401 Bearer token or cookie required
- AUTH_STRICT=1 상태 — 로그인 필요. cookie가 cross-domain으로 전송 안 되면 SameSite=none 확인.

### CORS 에러 (브라우저 콘솔)
- Render의 `COUNSELLOR_CORS_ORIGINS`에 프론트 URL이 정확히 (https://, trailing slash 없이) 들어가 있는지 확인.
- 환경변수 변경 후 Render가 자동 재배포 되었는지 확인.

### 403 CSRF token missing
- 프론트 코드(`src/lib/csrf.ts`, `src/lib/api.ts`)가 최신인지 확인. 로그인 후 `counsellor_csrf` cookie가 보이는지 (브라우저 DevTools → Application → Cookies).

### Render 빌드 실패 (psycopg2)
- `backend/pyproject.toml`의 `[pg]` extras 포함 확인. `buildCommand`가 `pip install -e ".[pg]"` 인지 확인.

### Render 무료 PostgreSQL 90일 만료
- Render 무료 DB는 90일 후 자동 삭제. 미리 백업 또는 `Starter` $7/월 업그레이드.

---

## 비용 요약 (월)

| 단계 | 비용 |
|------|------|
| 데모 (sleep OK) | **$0** |
| 데모 (sleep 없음) | $7 (Render Starter) |
| LLM 사용 (mock 유지 시) | $0 |
| LLM 사용 (GPT-4o-mini) | ~$5~30 (사용량 따라) |
| 도메인 (선택) | $15/년 |

**최소 $0, 권장 $14/월 (Render Starter $7 + Render PG Basic $7)**.

---

## 다음 단계 (실서비스 진입)

1. 학교 협약 + 위(Wee)센터 연계 협의
2. `ref/08_ai_law_impact_assessment.md §8.7` 12개 출시 전 체크리스트 충족
3. 임상 자문 위원회 4인 임명 (`ref/09 §9.1`)
4. 식약처 비의료기기 사전 자문
5. NCP 또는 KakaoCloud로 이관 (한국 데이터 거주)
6. HyperCLOVA X 도입 (한국어 임상 LLM)
7. 도메인 + 학교 SSO (NEIS 연계)
