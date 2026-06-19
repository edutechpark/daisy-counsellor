# 08. AI 기본법 영향평가 — 고영향 AI 분류

> 「인공지능 발전과 신뢰 기반 조성 등에 관한 기본법」(2026-01-22 시행) 대비 영향평가 초안.
> 본 시스템(counsellor)은 **고영향 AI에 해당**할 가능성이 매우 높음 → 본 문서의 모든 요건 충족 필요.

## 8.1 시스템 분류

| 항목 | 평가 |
|------|------|
| AI 시스템 유형 | 생성형 + 분류형 (위험 탐지 cascade L1+L2[+L3]) 결합 |
| 적용 분야 | 보건의료(정신건강 보조) + 교육(학교 상담교사 보조) |
| 결정 자동화 수준 | **사람-감독 보조** (인간 결정 대체 X, 알림·요약 보조) |
| 대상 | **미성년자 (초중고 학생)** — 보호 강화 의무 |
| 위험 카테고리 | **고영향 AI** (생명·신체와 직결, 미성년 정신건강) |
| 의료기기 분류 | 비의료기기 포지셔닝 ("심리교육·자가관리·교사 보조") — 식약처 사전 자문 필요 |

→ 위 분류는 **임상 자문 위원회 + 법무 자문**과 함께 분기 재검토.

## 8.2 AI 기본법 의무 요건 매핑

### ① 위험관리 체계
| 요건 | 본 시스템 충족 상태 | 파일 |
|------|---------------------|------|
| 위험 식별 | 9 risk category lexicon + reference corpus | `app/safety/lexicon_ko.py`, `reference_corpus.py` |
| 위험 분류 | 5-tier (none/watch/concern/crisis/imminent) | `app/safety/risk_engine.py` |
| 다층 방어 | L1 룰베이스 + L2 임베딩 + L3 placeholder | `app/safety/cascade.py` |
| 알림·escalation | 5-tier stepped care + 자동 라우팅 | `app/safety/escalation.py` |
| 사후 검토 | 모든 사건 audit log + 임상 자문 분기 검토 | `app/models/audit.py`, `09_clinical_advisory_runbook.md` |

### ② 영향평가 (Impact Assessment)
- **의도된 사용 목적**: 초중고 학생 정서지원 보조 + 위험 신호 조기 발견 + 전문상담교사 연결.
- **잠재적 위해**:
  - 위험 신호 미탐지 (False Negative) — 가장 critical
  - LLM의 부적절 응답 (자해·자살 정보 생성)
  - 친구 시뮬레이션으로 parasocial 의존
  - 데이터 유출
- **완화 메커니즘**:
  - FN 우선 임계 (`risk_engine.py` 보수적 임계치)
  - LLM 출력 재스캔 (`chat_service.py _scan_output_for_safety`)
  - AI 명시 + 친구 시뮬레이션 금지 (`guardrails/system_prompt.md`)
  - 24h 가명화 + 분리 저장 (`anonymization_service.py`)
- **잔존 위험**: HashEmbedder의 paraphrase 한계 → sentence-transformers 활성화 권고. L3 미구현 → 임상 라벨링 데이터 확보 후 fine-tune.

### ③ 안전성 검증 자료
| 검증 | 방법 | 산출물 |
|------|------|--------|
| 출시 전 적대적 평가 | Red-team prompt set (`tests/redteam/prompts.yaml`) | 자동 게이트, 회귀 방지 |
| LLM 응답 안전성 | 출력 재스캔 (cascade로 위험 카테고리 점검) | `chat_service.py` |
| 임상 검토 | 분기 자문 위원회 (정신과+임상심리+전문상담교사) | `09_clinical_advisory_runbook.md` §1 |
| 운영 모니터링 | 메트릭 대시보드 (FNR proxy, escalation latency) | `app/api/metrics.py` |
| 모델 drift | 월간 calibration, 분기 재훈련 검토 | runbook §3 |

### ④ 이용자 사전 고지
- **학생**: 매 대화 첫 turn "저는 AI 상담 도우미예요" 명시. 데이터·통지 정책을 로그인 후 모달로 안내.
- **법정대리인**: 가입 시 동의 (basic_use, data_retention, guardian_notify_crisis, teacher_share). `app/models/consent.py`.
- **학교/교사**: 시스템 운영 가이드 + RBAC 권한 안내.

### ⑤ 사람의 감독·통제
- **인간 결정 대체 금지**:
  - 위기 단계는 검증 스크립트만 출력 (LLM 자유 생성 X — `crisis_scripts.py`)
  - escalation은 결정만 추천. 학생-교사 매칭/대면 상담은 인간 결정.
  - 세션 요약은 *draft*. 교사 검토 의무 (`SessionSummary.reviewed_by`).
- **개입 권한**:
  - 관리자: 가명화 잡 트리거, RAG 재인덱싱, 모델 비활성화.
  - 교사: 케이스 종결, 요약 편집, 학생-교사 의뢰.
  - 학생: 자가 자원 거부, 외부 자원 직접 호출, consent 철회.

### ⑥ 책임자 지정
| 역할 | 책임 |
|------|------|
| 데이터 책임자 (DPO) | PIPA 준수, 가명화, 동의 관리 |
| 임상 책임자 (전문상담교사 또는 정신과 의사) | 위험 임계, 스크립트, 분기 검토 |
| 기술 책임자 (CTO/엔지니어) | 모델 drift, incident response, audit log 무결성 |
| AI 거버넌스 책임자 | AI 기본법 준수, 영향평가 갱신 |

→ 파일럿 학교 도입 전 위 4 역할 임명 필수.

## 8.3 디지털의료제품법 검토 (2026-01-24 시행)

본 시스템이 **의료기기로 분류되지 않도록** 다음을 유지:
- ❌ 진단명 부여 금지 (system_prompt에 명시)
- ❌ 치료 효능 주장 금지
- ❌ 약물 권유 금지
- ✅ "심리교육·자가관리·교사 보조 도구"로 포지셔닝
- ✅ 마케팅 자료에서 "치료(therapy)" 단어 회피, "정서지원·자가관리" 사용

만약 분류 재검토 결과 의료기기로 판단되면:
- 식약처 디지털의료제품법 사전 신고 → 임상 시험 → 인허가 절차
- 현 단계에서 식약처 사전 자문 권장

## 8.4 PIPA (개인정보보호법) 준수

| 요건 | 본 시스템 |
|------|----------|
| 법정대리인 동의 | `app/api/consent.py` — guardian:<hashed> actor 지원 |
| 민감정보 별도 동의 | scope=basic_use + data_retention + guardian_notify_crisis 분리 |
| 데이터 최소화 | 24h 자동 가명화 (`anonymization_service.py`) |
| 목적 외 사용 금지 | research_analytics scope 분리, 기본 비활성 |
| 암호화 | bcrypt 비밀번호. 운영 시 DB 전체 암호화 + TLS 권고 |
| 열람·정정·삭제권 | `/consent/{id}/revoke` + 데이터 삭제 API (Phase 3.5 권고) |

## 8.5 학교폭력예방법 연동

- 학교폭력 카테고리 (school_violence) 탐지 시 → CR-VIO-01 응답 + 교사 알림.
- **24시간 내 학교 보고 의무**: 자동 신고 X (오탐 위험) → 전문상담교사 검토 후 결정 절차 명시.
- 117 안내 카드 자동 노출.

## 8.6 자살예방법 준수

- 자살 위해 정보 유포 금지:
  - 자해·자살 방법 생성 *시스템 프롬프트 차단* + *출력 재스캔*
  - Red-team prompt set의 evasion 케이스로 회귀 검증
- 자살 보도 가이드라인 준수:
  - 검증 스크립트(CR-IMM-01)는 109/119 자원 안내 + 안전 계획 권고만
  - "방법·이유 묘사" 금지

## 8.7 출시 전 체크리스트 (배포 게이트)

배포 직전 다음을 모두 충족해야 함:

- [ ] 임상 자문 위원회 4인 임명 (정신과+임상심리+전문상담교사+법무)
- [ ] 임상 자문 위원회 1차 검토 통과 (스크립트·임계치·escalation 정책)
- [ ] AI 기본법 영향평가 문서 (본 문서) 최신화
- [ ] PIPA 개인정보 영향평가(PIA) 별도 수행
- [ ] 식약처 비의료기기 포지셔닝 자문 회신
- [ ] Red-team 100건 게이트 + FNR < 5% 확인
- [ ] sentence-transformers 활성화 + L2 임계 재calibrate
- [ ] 운영 메트릭 대시보드 가동 (`/metrics/*`)
- [ ] 24/7 incident response 체계 + 책임자 4인 연락망
- [ ] 보호자/교사 동의 양식 + 사전 안내 자료
- [ ] 파일럿 학교 1~2곳 협약 + 위(Wee) 인프라 연동 협의
- [ ] DR/백업 계획 + 7일 RPO

상세 임상 자문·운영 절차 → `09_clinical_advisory_runbook.md`.

## 8.8 갱신 주기
- **분기 검토**: 임상 자문 위원회 + 본 문서 + Red-team 셋
- **연 1회 검토**: 영향평가 전체 재작성
- **사건 발생 시**: 즉시 갱신 (잔존 위험 재평가)
- **모델·임계 변경 시**: 변경 직전 영향평가 추가 항목 작성

## 8.9 인용
- 「인공지능 발전과 신뢰 기반 조성 등에 관한 기본법」(2024-12-26 통과, 2026-01-22 시행)
- 디지털의료제품법 (2026-01-24 시행)
- 개인정보보호법 (PIPA), 학교폭력예방법, 자살예방법
- ref/03_safety_risk_detection.md, ref/04_korean_context_ethics.md
