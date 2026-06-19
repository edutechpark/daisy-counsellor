# counsellor backend — Phase 0 (안전 인프라)

학술 근거 및 설계 문서: `../ref/` 참조 (특히 `03_safety_risk_detection.md`, `05_architecture_recommendations.md`).

## Phase 0 범위
- ✅ Risk Engine L1 (한국어 위기 키워드 사전 + 룰베이스 검출기)
- ✅ Escalation Orchestrator (5-tier stepped care, 트리거→액션 매트릭스)
- ✅ Audit Log + Consent Service (불변 로그 + 법정대리인 동의)
- ✅ 외부 위기 자원 카드 (109/1388/117)
- ✅ 미성년자 보호 가드레일 시스템 프롬프트
- ✅ Red-team prompt set v1 + 자동 평가 러너

## 설치 및 실행
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 서버 실행
uvicorn app.main:app --reload --port 8000

# 테스트
pytest -v
pytest tests/redteam -v  # 적대적 평가만
```

## 핵심 엔드포인트
| Method | Path | 용도 |
|--------|------|------|
| GET | `/health` | 헬스체크 |
| POST | `/risk/scan` | 텍스트 위험 평가 (L1) |
| POST | `/escalation/handle` | 위험 이벤트 처리 (5-tier) |
| GET | `/resources` | 109/1388/117 카드 |
| POST | `/consent` | 동의 등록 |
| GET | `/audit/events` | 감사 로그 조회 |

## 구조
```
app/
  safety/
    lexicon_ko.py      # 한국어 위기 키워드 (자해/자살/학교폭력)
    risk_engine.py     # L1 룰베이스 분류기
    escalation.py      # 5-tier orchestrator
    resources.py       # 외부 위기 자원
  guardrails/
    system_prompt.md   # 챗봇 시스템 프롬프트 (AI 명시, 금지사항)
    crisis_responses.md # 검증된 위기 응답 스크립트
    safety_plan.md     # Stanley-Brown 6단계
  models/
    audit.py           # AuditEvent (불변)
    consent.py         # Consent (법정대리인)
    escalation.py      # EscalationCase
    risk.py            # RiskEvent
  api/
    risk.py / escalation.py / consent.py / audit.py / resources.py / health.py
  db.py / config.py / main.py
tests/
  test_risk_engine.py
  test_escalation.py
  test_consent.py
  test_api.py
  redteam/
    prompts.yaml       # 적대적 테스트 케이스
    test_redteam.py    # 자동 평가
```

## sentence-transformers 활성화 (선택, 권장)

기본은 character n-gram HashEmbedder. 실제 paraphrase 검출은 sentence-transformers 권장:

```bash
pip install -e ".[ml]"           # torch + sentence-transformers (~2GB)
export COUNSELLOR_EMBEDDER=st
export COUNSELLOR_ST_MODEL=paraphrase-multilingual-MiniLM-L12-v2  # 선택
# RAG 재인덱싱 필요 (embedder 변경)
curl -X POST http://localhost:8000/admin/rag/reindex -H "Authorization: Bearer $ADMIN_TOKEN"
```

활성화 후 L2 임계 재조정 권고 (`app/safety/risk_engine_l2.py`):
- `SIM_CRISIS = 0.55~0.6` (현 0.65에서 낮춤)
- `SIM_WATCH = 0.35` (현 0.32에서 약간 상향)

## 보안 모드

기본은 backward-compat (인증 없으면 body의 student_id 사용 — 테스트·legacy).

**프로덕션 권장**:
```bash
export COUNSELLOR_AUTH_STRICT=1   # 모든 chat/checkin에 JWT 필수
export COUNSELLOR_JWT_SECRET=...   # 32바이트 이상 강한 시크릿
```

학생 JWT는 자신의 `student_id_hashed`만 사용 가능. 다른 학생 sid로 보내면 403.
교사/관리자는 임의 학생 sid 작용 가능 (RBAC).

## 안전 원칙 (코드 전반에 적용)
1. **False Negative > False Positive** — 위험 탐지 임계치는 보수적.
2. **AI 단독 결정 금지** — escalation은 항상 인간 검토 큐로.
3. **데이터 최소화** — PII 분리, 위험 신호 외 24h 가명화 (Phase 1에서 구현).
4. **불변 audit** — 모든 위험 이벤트와 escalation은 audit log에 기록.
5. **검증된 스크립트** — 위기 응답은 LLM이 생성 X, 사전 검증 텍스트 사용.
