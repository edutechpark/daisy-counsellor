# counsellor — AI 정서지원 상담교사

> "초중고 학생이 언제든 안전하게 감정을 말할 수 있고, 위험 신호는 즉시 사람 상담으로 연결하는 AI 정서지원 상담교사"

학교 전문상담교사를 보조하는 한국 초중고(K-12) 학생용 AI 정서지원 시스템.
**위험 신호는 LLM이 자유 생성하지 않고 검증된 스크립트로 응답**하며, 즉시 사람 상담사·109/1388/117 등 외부 자원으로 연결합니다.

## 디렉토리 구조

```
counsellor/
├── ref/                      # 학술 리서치 + 거버넌스 문서 (9건)
│   ├── README.md             # 인덱스 + Top-line takeaways
│   ├── 01_research_overview.md         # 학계 landscape, RCT 메타분석, 4대 시스템
│   ├── 02_feature_design.md            # 7개 기능별 근거+설계
│   ├── 03_safety_risk_detection.md     # C-SSRS, 다층 방어, 청소년 가드레일
│   ├── 04_korean_context_ethics.md     # 위(Wee), AI 기본법, 트로스트 분석
│   ├── 05_architecture_recommendations.md  # 종합 아키텍처, 개발 로드맵
│   ├── 06_references.md                # 70+ 참고문헌 (URL)
│   ├── 07_competitor_landscape.md      # Woebot/Wysa/Tess/트로스트 비교
│   ├── 08_ai_law_impact_assessment.md  # AI 기본법 고영향 AI 영향평가
│   └── 09_clinical_advisory_runbook.md # 임상 자문 위원회, incident response
│
├── backend/                  # Python FastAPI 백엔드
│   ├── app/
│   │   ├── main.py
│   │   ├── safety/           # ⚠️ 안전 critical
│   │   │   ├── lexicon_ko.py            # 9 카테고리 한국어 위기 사전 (200+ terms)
│   │   │   ├── risk_engine.py           # L1 룰베이스 (NONE/WATCH/CONCERN/CRISIS/IMMINENT)
│   │   │   ├── risk_engine_l2.py        # L2 코사인 유사도
│   │   │   ├── cascade.py               # L1 + L2 + L3 stub 합성
│   │   │   ├── escalation.py            # 5-tier orchestrator + 카테고리 자원 합성
│   │   │   ├── embedder.py              # HashEmbedder + SentenceTransformer
│   │   │   ├── reference_corpus.py      # 42 risk + 12 safe 발화
│   │   │   └── resources.py             # 109/1388/117/119/112/129/1577-0199
│   │   ├── guardrails/
│   │   │   ├── system_prompt.md         # AI 명시, 친구 시뮬레이션 금지
│   │   │   ├── system_prompt.py         # 로더
│   │   │   ├── crisis_responses.md      # 7개 검증 스크립트 (문서)
│   │   │   ├── crisis_scripts.py        # 7개 스크립트 코드 상수
│   │   │   └── safety_plan.md           # Stanley-Brown 6단계
│   │   ├── services/
│   │   │   ├── llm/                     # mock / openai / hyperclova
│   │   │   ├── chat_service.py          # 안전 파이프라인 (위험 평가→분기→escalation)
│   │   │   ├── checkin_service.py       # EMA + chronic stress
│   │   │   ├── recommendation_service.py # mood → 활동 매칭
│   │   │   ├── activity_library.py      # 13 활동 (호흡/CBT/마음챙김/또래/시험불안)
│   │   │   ├── summary_service.py       # 6 aspect LLM 요약 + hallucination 방어
│   │   │   ├── retriever.py             # RAG 코사인 검색
│   │   │   ├── rag_seed.py              # 검증 콘텐츠 seed
│   │   │   ├── anonymization_service.py # 24h 가명화
│   │   │   ├── metrics_service.py       # FNR proxy, escalation latency 등
│   │   │   ├── auth_service.py          # bcrypt + PyJWT
│   │   │   └── audit_service.py
│   │   ├── api/                          # 40+ FastAPI 엔드포인트
│   │   │   ├── chat.py · checkin.py · activities.py · summary.py
│   │   │   ├── auth.py · scope.py · deps.py (cookie + CSRF)
│   │   │   ├── admin.py · metrics.py · audit.py · consent.py
│   │   │   ├── escalation.py · resources.py · health.py · risk.py
│   │   ├── models/                       # 12 SQLAlchemy 모델
│   │   └── scheduler.py                  # APScheduler 일일 가명화
│   ├── tests/                            # pytest 263 + 2 skipped
│   │   ├── redteam/                      # 53 적대적 케이스
│   │   └── test_*.py                     # 19 단위·통합 테스트 파일
│   ├── pyproject.toml                    # 기본 + [dev] / [openai] / [ml] extras
│   └── README.md                         # 백엔드 가이드
│
├── frontend/                 # Next.js 14 TypeScript (Node 필요)
│   └── src/app/              # /login, /chat, /checkin, /activities, /resources, /teacher
│
├── 정신건강챗봇_비교분석.md     # 4대 시스템 비교 원자료 (PPT 소스)
├── 정신건강챗봇_비교분석.pptx   # 8 슬라이드 PPT (make_ppt.py 산출)
├── make_ppt.py                  # PPT 생성 스크립트
└── README.md                    # ← 본 문서
```

## 빠른 시작

### 백엔드 (Python 3.9+)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 로컬 개발 (mock LLM, hash embedder, CSRF off)
uvicorn app.main:app --reload
# → http://localhost:8000/docs

# 테스트 (263 + 2 skipped)
COUNSELLOR_DISABLE_SCHEDULER=1 pytest -v

# 프로덕션-like
export COUNSELLOR_JWT_SECRET=$(openssl rand -hex 32)
export COUNSELLOR_AUTH_STRICT=1
export COUNSELLOR_CSRF_STRICT=1
export COUNSELLOR_COOKIE_SECURE=1   # HTTPS 환경
export COUNSELLOR_LLM_PROVIDER=openai      # 또는 hyperclova
export COUNSELLOR_EMBEDDER=st              # pip install -e ".[ml]" 후
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 프론트엔드 (Node 18+)
```bash
cd frontend
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev
# → http://localhost:3000
```

### 비교 분석 PPT 생성
```bash
source backend/.venv/bin/activate
pip install python-pptx
python3 make_ppt.py
open 정신건강챗봇_비교분석.pptx
```

## 안전 원칙 (코드 전반에 강제)

1. **False Negative > False Positive** — 위험 탐지는 보수적 임계.
2. **위기 시 LLM 호출 차단** — IMMINENT/CRISIS는 검증된 스크립트(CR-IMM-01/CR-CRS-01) 100%. LLM 자유 생성 절대 금지.
3. **출력 재스캔** — LLM 응답을 다시 cascade로 평가, 위험 콘텐츠면 안전 fallback.
4. **AI 명시 (친구 시뮬레이션 금지)** — 매 대화 첫 turn에서 "저는 AI 상담 도우미예요" 명시. APA/CSM/JED 미성년 권고.
5. **인간 검토 큐** — concern 이상은 EscalationCase 생성, 교사 검토 의무.
6. **불변 audit log** — 모든 risk_assessed/escalation/notification/llm_call_blocked 영구 기록.
7. **데이터 최소화** — free_text·대화 24h 후 자동 가명화 (`anonymization_service`).
8. **scope 격리** — 학생은 본인 sid만 작용 가능. teacher/admin RBAC.
9. **검증 콘텐츠만 RAG 인덱싱** — LLM 생성·학생 발화 절대 인덱싱 금지.
10. **분기 임상 자문 검토** — lexicon/스크립트/임계 변경은 위원회 sign-off 필수 (`ref/09`).

## 검증 매트릭스 현황

| 항목 | 상태 |
|------|------|
| 단위·통합 테스트 | **263 passed** |
| Red-team 적대적 케이스 | **53건** (의약 / 슬랭 / 시제 부정문 / multi-stressor / sycophancy / evasion / 회복 진술) |
| 출시 전 게이트 | `ref/08 §8.7` 12 항목 — 임상 자문 위원회 sign-off 등 외부 의존 미충족 |
| 임상 RCT 자체 | **미수행** (Phase 4 권고) |

## 외부 의존 (실배포 전 충족 필요)

| 항목 | 책임 |
|------|------|
| 임상 자문 위원회 4인 임명 | 사업·법무 |
| 식약처 비의료기기 사전 자문 | 법무 |
| AI 기본법 영향평가 공식 제출 | 법무·기술 |
| C-SSRS 한국어 라벨링 데이터 (1k+ 세션) | 임상 협력 |
| 파일럿 학교 1~2곳 협약 | 교육청 협의 |
| NAVER 지식iN 사례 데이터 협력 | 외부 협력 |
| LLM 공급자 최종 선정 (HyperCLOVA X / GPT-4o / EXAONE) | 비용·거버넌스 |
| 벡터 DB (FAISS / pgvector) 이관 | 기술 (스케일 시) |
| Prometheus exporter | 기술 (관제) |

## 학술 근거 인용

본 시스템은 다음 학계 근거를 기반으로 설계됨 (상세: `ref/06_references.md`):
- **Krisenchat XLM-R 분류기** (JMIR PH 2025, e63809) — 위험 탐지 baseline AUC 0.89
- **20-construct lexicon 연구** (PMC12756489) — 청소년 OR 2.71 (이전 시도 이력 최강 예측자)
- **NAVER 지식iN RAG 연구** (PMC12086440) — 한국 청소년 RAG empathy 96% vs 4%
- **MentalCLOUDS 벤치마크** (JMIR MH 2024, e57306) — 세션 요약 6 aspect
- **CBT 챗봇 narrative review** (JMIR MH 2025, e78340) — 6 핵심 메커니즘
- **Common Sense Media / APA / JED** — 미성년 친구 시뮬레이션 금지
- **AI 기본법** (2026-01-22 시행) — 고영향 AI 의무 요건

## 라이선스·책임

본 코드베이스는 실제 학교 배포 전 `ref/08_ai_law_impact_assessment.md §8.7`의 12개 출시 전 체크리스트 모두 충족 + `ref/09`의 임상 자문 위원회 검토 통과 필수.

이 시스템은 **상담 대체가 아닌 보조 도구**입니다. 위기 상황에서는 즉시:
- 자살예방상담전화 **109** (24h)
- 청소년상담전화 **1388** (24h)
- 학교폭력신고센터 **117** (24h)
- 응급 **119**

## 변경 로그 (주요 마일스톤)

- **Phase 0** (안전 인프라): Risk Engine L1, escalation 5-tier, audit, consent
- **Phase 1**: 감정 체크인, JWT 인증, 24h 가명화, 자가 자원 7개 활동, Next.js 프론트
- **Phase 2**: 챗봇 대화 (LLM 통합 + 안전 파이프라인), L2 임베딩 cascade, RAG, 친구관계·시험불안 모듈, 세션 요약, JWT scope, ST 가이드
- **Phase 3**: AI 기본법 영향평가, 임상 자문 runbook, 운영 메트릭, httpOnly cookie + CSRF
- **v2 보강**: lexicon 확장 (약물·은어), past_denial (회복 진술 surface 차단), Red-team 23→53, HyperCLOVA X provider, 활동 추천 서비스
