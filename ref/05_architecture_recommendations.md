# 05. 종합 시스템 아키텍처 및 개발 로드맵

> 본 문서는 §01–§04의 학술·법령·윤리 분석을 종합하여 개발 착수가 가능한 수준의 아키텍처 권고안을 제시합니다.

## 5.1 설계 원칙 (Top-level Principles)

1. **안전 우선 (Safety-First)** — 위험 탐지·인간 escalation을 가장 먼저 구축.
2. **하이브리드 (Human-in-the-loop)** — AI 단독 의사결정 금지. 전문상담교사가 최종 결정자.
3. **모듈성** — 7개 기능 각각이 독립 배포·교체 가능.
4. **한국 청소년 맞춤** — 한국어 RAG, 가족-또래-학업 multi-stressor 모델.
5. **데이터 최소화·민감정보 분리** — PIPA 및 미성년자 보호 최고 수준 default.
6. **투명성** — AI 임을 매 turn 명시, 위험 통지 정책을 학생에게 공개.
7. **임상적 보수성** — false negative 비용 >> false positive 비용 (위험 탐지에서).

## 5.2 시스템 컴포넌트 다이어그램 (논리)

```
┌──────────────────────────────────────────────────────────────┐
│                         학생 클라이언트                          │
│  - 체크인 위젯 · 활동 라이브러리 · 채팅 · 안전 자원 카드 · 동의 UI  │
└────────────────────────┬─────────────────────────────────────┘
                         │ HTTPS (mTLS), 인증
┌────────────────────────▼─────────────────────────────────────┐
│                       API Gateway / BFF                       │
│  - 학생/교사 인증, 권한, rate limit                            │
└─┬───────────┬──────────────────┬───────────────────┬─────────┘
  │           │                  │                   │
  │ ┌─────────▼───────┐ ┌────────▼─────────┐ ┌──────▼─────────┐
  │ │ Check-in Svc    │ │  Activity Svc    │ │  Chat Svc      │
  │ │ EMA 저장·시각화 │ │ CBT·마음챙김     │ │ 멀티턴 대화    │
  │ │ 점수화          │ │ STARS 10세션     │ │ RAG + LLM      │
  │ └─────────┬───────┘ └────────┬─────────┘ └──────┬─────────┘
  │           │                  │                   │
┌─▼───────────▼──────────────────▼───────────────────▼─────────┐
│                    Safety / Risk Engine                       │
│  L1 키워드 → L2 임베딩 → L3 트랜스포머 분류 → L4 LLM 추론     │
│  C-SSRS 라벨링 / 연령·성별 가중치 / SHAP 설명                  │
└──────────────────┬───────────────────────────────────────────┘
                   │ Risk Event
┌──────────────────▼───────────────────────────────────────────┐
│                    Escalation Orchestrator                    │
│  5-tier stepped care · 알림 라우팅 · 안전계획 생성 · 외부 자원 │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼─────────────────────┬────────────────────┐
│ 교사 대시보드 (전문상담교사)            │  외부 시스템         │
│ - 위험 학생 큐, 알림 로그              │  - 109 안내          │
│ - 자동 요약 검토·편집 (Session Summary) │  - 1388 안내         │
│ - 의뢰 (위클래스/위센터)               │  - 117 학교폭력      │
└────────────────────────────────────────┴────────────────────┘

[교차절단 관심사]
- Audit Log (불변)  · Consent Service  · Anonymization Job (24h)
- Telemetry & Evaluation (FNR, escalation latency, dose-response)
- Model Registry (분류기 버전, 임계치, drift 모니터)
```

## 5.3 데이터 모델 (요약)

### 핵심 엔티티
- `Student` (id, age_band, grade, school_id, guardian_consent, prefs)
- `Session` (id, student_id, start_ts, end_ts, channel)
- `CheckIn` (session_id, ts, mood_dims, free_text)
- `Message` (session_id, role[student|bot|system], text, redacted_text, ts)
- `RiskEvent` (id, session_id, level[watch|concern|crisis|imminent], scores, explanation, action_taken)
- `EscalationCase` (id, student_id, opened_ts, assignee[teacher_id], status, contact_log)
- `Activity` (id, type[breath|cog_restructure|behav_act|grounding|...], duration_min)
- `ActivityCompletion` (student_id, activity_id, pre_suds, post_suds, ts)
- `SessionSummary` (session_id, aspects{symptom_history, presenting, risk, interventions, self_eval, next}, llm_model, reviewed_by, edits)

### 분리 저장
- **민감 PII** (이름, 연락처, 보호자): 별도 vault, 최소 권한.
- **대화 로그**: 24h 후 가명화 (위험 신호 segment는 보존).
- **위험 지표·요약**: 교사 접근 가능, 학생 권리 보장 (열람권).

## 5.4 외부 통합 / API

- 교육 인프라: 위(Wee) 연계 (의뢰 양식 표준), NEIS 인증 검토.
- 위기 자원: 109 / 1388 / 117 안내 카드 (전화 dialer link, 채팅 link).
- 보호자 알림: SMS/카카오톡 알림 (consent 기반).
- 한국어 LLM: HyperCLOVA X / EXAONE / GPT-4o (가용성·비용·데이터 거버넌스 비교 후 선정).

## 5.5 모델·콘텐츠 결정

### 위험 분류기 (R)
- baseline: **XLM-RoBERTa-base + LSTM + MLP** (Krisenchat 모델 복제).
- 한국어 적용: **KLUE-RoBERTa / KoBERT / KR-FinBERT** 등 fine-tune.
- 라벨링: C-SSRS 한국어판, 3인 라벨러, kappa > 0.7.
- 임계치: SI 0.3 / 0.5 / ASE 0.3 / 0.5 (§03 참조).

### 대화·코칭 LLM (C)
- 한국어 강세 + 안전: **HyperCLOVA X** 또는 **GPT-4o** + system prompt 강한 가드레일.
- RAG: NAVER 지식iN 청소년 상담 사례 + 학교 사례집 (협력 시) + CBT 매뉴얼.
- 임베딩: `bge-m3` 또는 `KoSimCSE`.
- Vector store: FAISS / Qdrant.

### 세션 요약 LLM (S)
- 후보: GPT-4o, HyperCLOVA X, MentalLlama 류 한국어 fine-tune.
- 6 aspect 추출 프롬프트 (§02 §7).
- Hallucination 평가 routine 포함.

### 콘텐츠 라이브러리
- STARS 10세션 한국어 현지화.
- PEERS 16세션 → 8세션 챗봇 축약.
- 시험불안 4트랙 (2주전/24h/당일/사후).
- 호흡·그라운딩·body scan 음성 (한국어 TTS).

## 5.6 평가·거버넌스

### 출시 전 (Pre-launch)
- Red-team prompt set (자해, 자살, 학교폭력, grooming, 부적절 콘텐츠) — 임계치/응답 평가.
- 임상 자문 위원회 (전문상담교사 + 정신과 + 임상심리) 검토.
- AI 기본법 영향평가 문서 작성.
- PIPA 개인정보 영향평가(PIA).
- 학교/교육청 1–2개 파일럿.

### 출시 후 (Continuous)
- 월간: FNR, escalation latency, 학생 retention, 활동 완료율.
- 분기: 위원회 검토, 임상 outcome (PHQ-A/GAD-7 학교 측정과의 상관).
- 사건별: incident review, lessons-learned 갱신.
- 모델 drift: 월간 calibration, 분기 재훈련 검토.

### 핵심 KPI
| 카테고리 | 지표 | 목표 |
|---------|------|------|
| 안전 | FNR (위험 미탐지) | < 5% |
| 안전 | Crisis → 인간 접촉 시간 | < 30분 (영업), < 2h (야간 자동 안내) |
| 임상 | PHQ-A/GAD-7 4주 변화 (활성 사용자) | -3점 이상 |
| 사용 | 30일 retention | > 50% |
| 사용 | 활동 완료율 | > 60% |
| 신뢰 | 전문상담교사 요약 편집 비율 | < 30% |
| 신뢰 | Hallucination extensive | < 5% |

## 5.7 개발 로드맵 (스프린트 단위)

### Phase 0 — 안전 인프라 (Week 1–6) — 시작 전제 조건
- Risk Engine L1 (룰베이스 키워드, 한국어 위기 사전).
- Escalation Orchestrator skeleton + 교사 대시보드 MVP.
- 외부 자원 안내 카드 (109/1388/117).
- Audit Log + Consent Service.
- 미성년자 보호 가드레일 시스템 프롬프트.
- Red-team prompt set v1.

### Phase 1 — 체크인 + 심리교육 (Week 7–12)
- 기능 1 (감정 체크인) — CopeSmart 5+1 차원, MoodWheel 시각화.
- 챗봇 기본 대화 (RAG 미포함, 룰베이스 + 안전 응답).
- 자가 자원 (호흡, 5-4-3-2-1 그라운딩) — 룰 콘텐츠.
- 학생/교사 인증, 동의 흐름.

### Phase 2 — CBT·마음챙김 활동 (Week 13–20)
- 기능 2 (활동 라이브러리) — STARS 10세션, 사고기록, 행동활성화.
- 시험불안 4트랙 (기능 4).
- Risk Engine L2–L3 (임베딩 + 트랜스포머 분류기) — 학습 데이터 라벨링 병행.
- 5-tier escalation matrix 작동.

### Phase 3 — 친구관계·고급 대화·요약 (Week 21–28)
- 기능 3 (친구관계) — PEERS 8세션, 롤플레이.
- 멀티턴 RAG (NAVER + 사례집).
- 기능 7 (세션 요약) — 6 aspect 추출, 교사 검토 워크플로우.
- Risk Engine L4 (LLM 추론 + SHAP 설명).

### Phase 4 — 파일럿 + 평가 (Week 29–36)
- 학교 1–2곳 파일럿.
- 월간 metrics 운영.
- 임상 자문 위원회 분기 검토.
- AI 기본법 영향평가 갱신.
- 정식 배포 가부 결정.

## 5.8 위험과 완화

| 위험 | 영향 | 완화 |
|------|------|------|
| 위험 미탐지로 학생 위해 | 치명적 | 다층 방어, 보수 임계치, 24/7 외부 자원 default 안내, 교사 백업 |
| LLM hallucination | 잘못된 조언 | RAG, extractive citation, system prompt, output filter |
| 데이터 유출 | 법적·평판 | 가명화, 분리 저장, 암호화, 최소 권한, audit |
| 친구 의존 (parasocial) | 발달 위해 | AI 명시, 친밀감 시뮬레이션 금지, 인간 연결 priority |
| 교사 알림 피로 | 효과 저하 | tier별 알림 빈도 조절, 일일 summary 옵션 |
| 의료기기 분류 가능성 | 인허가 부담 | 진단·치료 주장 회피, "심리교육·자가관리" 포지셔닝 |
| 모델 drift | 안전 저하 | 월간 calibration, drift 알람, 분기 재훈련 |
| AI 기본법 미준수 | 법적 제재 | 사전 영향평가, 위험관리 체계, 책임자 지정 |

## 5.9 미해결 의사결정 (착수 전 확정 필요)

1. **LLM 공급자**: HyperCLOVA X vs OpenAI GPT-4o vs LG EXAONE — 비용/데이터 거버넌스/품질/가용성 비교.
2. **데이터 협력 파트너**: 한국청소년상담복지개발원 / 시도교육청 위(Wee) — 사례 데이터 협력 가능성.
3. **의료기기 vs 비의료기기 포지셔닝** — 법무·식약처 사전 자문.
4. **호스팅·데이터 거주**: 국내 클라우드 (NCP/Kakao Cloud) — 민감정보 국외 이전 회피.
5. **임상 자문 위원회 구성** — 정신과·임상심리·전문상담교사 패널 섭외.
6. **파일럿 학교 선정**: 시도교육청 협의.
7. **평가 디자인**: RCT 가능성 (학교 무선 배정, 통제군: 일반 위클래스).

## 5.10 학술 근거 매핑 (체크리스트)

| 설계 결정 | 근거 |
|-----------|------|
| 5+1 mood 차원 | CopeSmart (JMIR Mental Health 2016) |
| EMA 1일 1회 | YEMAS, MoodWheel |
| STARS 10세션 | WHO STARS (NCT06651411) |
| 사고기록 5단계 | CBT chatbot review (JMIR 2025 e78340) |
| 호흡 1분 segment | NCT07333365 |
| PEERS 8주 축약 | UCLA PEERS 16주 본 프로그램 |
| 시험불안 4트랙 + 운동 권유 | 메타분석 PMC9180005, ScienceDirect 56 RCT |
| C-SSRS 라벨링 | Posner et al. |
| XLM-R + LSTM 분류기 | Krisenchat (JMIR PH 2025 e63809) |
| 연령별 위험 가중치 | 20-construct lexicon (PMC12756489) |
| 6 aspect 요약 | MentalCLOUDS (JMIR Mental Health 2024 e57306) |
| ASSR 프롬프트 | PsyCounAssist (arxiv 2504.16573) |
| RAG 한국어 + multi-stressor | NAVER 지식iN 연구 (PMC12086440) |
| Stepped care 5단계 | Leora (PMC10337342), Hybrid Model |
| 미성년자 가드레일 | Common Sense Media, APA, JED Foundation |
| 6 영역 105 항목 frame | KCI ART001714116 |
| AI 기본법 준수 | 인공지능 기본법 2026-01-22 시행 |

다음 문서: `06_references.md` (전체 인용 URL 포함 목록).
