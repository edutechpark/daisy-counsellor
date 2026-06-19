# 02. 7개 기능별 문헌 근거 및 설계 권고

각 기능마다 **근거 문헌 → 설계 원칙 → 구현 디테일** 순으로 정리.

---

## §1 감정 체크인 (Emotion Check-in)

### 근거 문헌
- **CopeSmart App** (JMIR Mental Health 2016): 아일랜드 15–18세 208명, 학교 기반 EMA. 매일 happiness/sadness/anger/stress/worry + 일일 문제 + coping self-efficacy 입력. 일일 평균 정서 평정이 표준화된 정서 distress 척도와 상관 → **EMA 데이터의 임상적 타당성 입증**.
- **MoodWheel App** (JEBP 2024): 청년 대상 EMA 사용성 검증. 스트레스/전반적 정신건강 정확 평가.
- **YEMAS (Youth Ecological Momentary Assessment System)**: 자동 텍스트 기반 일일 보고, 개인·사회 요인 실시간 수집.
- **4–10세 EMA 파일럿** (PMC10468030): 어린 아동까지 EMA 가능성 입증.

### 설계 원칙
1. **간결성 우선**: 매일 30초 이내 완료. 6 이모지/슬라이더 정도가 표준.
2. **타당성 있는 차원**: happiness, sadness, anger, stress, worry (CopeSmart 5차원) + 한국 청소년 맥락에서 학업불안 1차원 추가.
3. **단순한 self-report에 그치지 않기**: "오늘 어떤 일이 있었나요?" 짧은 자유서술 → LLM이 multi-stressor 패턴 추출 (NAVER RAG 연구 §1.3 참조).
4. **연령 적응**: 초등 저학년은 이모지 5단계, 중고등은 PHQ-2/GAD-2 변형 가능.

### 구현 권고
- **저장 스키마**: `{ student_id_hashed, timestamp, mood_dim: {happiness, sadness, anger, stress, worry, academic_anxiety}, free_text, derived_tags[] }`
- **시각화**: MoodWheel 스타일 (감정 차원을 2D 원으로) — 학생이 자기 추이를 볼 수 있어야 자기조절감↑.
- **임계치 트리거**: 7일 연속 stress > 4, 또는 free_text에 위험 키워드 → 위험 탐지 모듈(§5)로 자동 라우팅.
- **EMA 주기**: 매일 1회 (하교 직후), 주 1회 종합 reflection.

### 평가 지표
- 30일 retention (Wysa 기준 60%+ 목표)
- EMA 응답률
- EMA 점수와 PHQ-9/GAD-7 학기 측정치 간 상관 (target r > 0.4)

---

## §2 스트레스·불안 완화 활동

### 근거 문헌
- **CBT 챗봇 narrative review** (JMIR Mental Health 2025, e78340): 6가지 핵심 CBT 메커니즘 (§1.2 참조).
- **WHO STARS** (NCT06651411): 청소년용 챗봇 기반 스트레스 관리, 10세션 (심리교육 → 정서조절 → 행동활성화 → 사고 도전 → 재발예방).
- **Interactive Mindfulness Breathing ChatGPT** (NCT07333365): 15분 호흡명상, 1분 segment, settling instructions로 시작.
- **MBI vs CBT 메타분석** (PMC11831082): MBI와 CBT 모두 청소년 사회불안에 효과.
- **Brief respiratory/embodiment/cognitive/mindfulness 리뷰** (Frontiers 2024): 단기 state anxiety 감소에 효과 입증.

### 설계 원칙
1. **모듈식 콘텐츠**: 5–15분 단위. 학생이 짧은 시간에 완결 가능.
2. **3 트랙 병행**:
   - **즉각 진정 (Calm Now)**: 박스호흡, 5-4-3-2-1 그라운딩, body scan — 1–5분.
   - **CBT 트랙**: 사고기록(thought record), 인지 재구조화, 행동활성화 스케줄링 — 10–15분.
   - **마음챙김 트랙**: 호흡, body scan, loving-kindness — 10–15분.
3. **하이브리드 콘텐츠**: 핵심 스크립트는 룰베이스(임상적 검증 텍스트), 대화·맞춤은 LLM. 안전성·일관성 보장.

### 구현 권고
- **STARS 10세션 구조 채택**: psychoeducation → emotion regulation → behavior activation → thought challenging → relapse prevention. K-12 맥락으로 시나리오 현지화.
- **호흡 활동 UX**: 시각 anchor(원 확장/축소), 음성 가이드(한국어 TTS), 1분 segment.
- **Behavioral Activation 예시 (청소년 맞춤)**: "오늘 5분만 산책", "친구에게 안부 메시지 1통", "좋아하는 음악 1곡 끝까지 듣기".
- **사고기록**: 자동 상황 → 자동 사고 → 감정(0–10) → 증거 점검 → 균형잡힌 사고 5단계.
- **Engagement nudge**: Wysa의 dose-response (주 2회+ → PHQ-9 5점+) 기반으로 푸시 알림 / 학교 게이미피케이션.

### 평가 지표
- 활동 완료율
- 활동 전후 SUDS(주관적 distress 0–10) 감소
- 4–8주 PHQ-9/GAD-7 변화

---

## §3 친구관계 상담

### 근거 문헌
- **JCCAP 2005 (PEERS 그룹)**: best friendship의 긍정 특성이 사회불안 예방, relational victimization은 사회불안 예측.
- **UCLA PEERS® for Adolescents**: 16주 그룹, 친구 만들기/유지, 대화 진입·종료, 디지털 커뮤니케이션, 유머, get-together 조직, 좋은 sport되기, 의견 불일치 다루기, 평판 회복, 놀림·괴롭힘 다루기. **사회불안·우울 유의 감소**.
- **JMIR 2017 / 호주 8주 친구 그룹 프로그램**: 중학생 대상 우정 quality 강화.
- **Network/Peer-led intervention 리뷰 (Veenstra 2026, Sage)**: 또래 영향 활용 개입 종합.

### 설계 원칙
1. **챗봇은 1:1 코칭 역할**: 그룹 PEERS를 대체하지 않음. 그룹 프로그램의 사후 적용·복습 코치.
2. **시나리오 기반 롤플레이**: "친구가 답장을 안 해요" 같은 구체 상황을 LLM이 코칭.
3. **갈등 해결 프로토콜**: PEERS의 "의견 불일치 다루기" 단계화 — 진정 → 관점 듣기 → 자기 입장 표현 → 타협 → 평가.
4. **사이버 괴롭힘·관계 victim화**: 별도 흐름. 가해/피해 진술 시 위험 탐지 트리거.

### 구현 권고
- **사례 라이브러리**: NAVER 지식iN 한국 청소년 또래 사례 → RAG 검색.
- **롤플레이 시뮬레이터**: 챗봇이 친구 역할 → 학생이 메시지 연습 → 챗봇이 피드백.
- **사회 기술 모듈**: PEERS 16주를 8주 챗봇 버전으로 축약 (대화 진입/종료, 디지털 매너, 의견 불일치).
- **위험 분기**: "친구가 나를 따돌려요", "온라인에서 욕먹어요" → 학교폭력 정책 안내 + 전문상담교사 연결(§6).

### 평가 지표
- 사회불안 척도 (SAS-A) 4–8주 변화
- 자기효능감 (Friendship Self-Efficacy Scale)
- 학교폭력 신고/위(Wee)센터 연계 건수

---

## §4 시험불안 상담

### 근거 문헌
- **Test anxiety 메타분석 (137편)**: 행동치료/CBT가 시험불안 감소 및 학업성취 향상에 효과.
- **56 RCT 메타분석 (Sci Direct)**: BT, CT, 심리+사회기술 훈련 효과 입증.
- **운동 개입 메타분석** (PMC9180005): 주 2–3회, 20분, 유산소(어떤 강도든), 4주+ → 시험불안 유의 감소.
- **iCBT 메타분석** (ResearchGate 368856709): 대학생 인터넷 CBT가 불안에 중-대 효과.

### 설계 원칙
1. **3축 통합**: (1) 인지(시험에 대한 catastrophizing 재구조화), (2) 행동(공부 계획, 시험 시뮬레이션), (3) 신체(운동, 호흡, 수면).
2. **시기별 트랙**:
   - **시험 2주+ 전**: 학습 계획, 인지 재구조화.
   - **시험 직전 (24–48h)**: 행동 ritual, 호흡, 자기진술 카드.
   - **시험 중 (당일 아침)**: 5분 그라운딩.
   - **시험 후**: 결과 무관 행동 강화, 자기 비판 재구조화.
3. **학업성취와의 인과 분리**: 챗봇은 점수 향상을 약속하지 않음. 불안 감소·수면·집중력이 목표.

### 구현 권고
- **사고 기록 시험 특화 템플릿**: "시험을 못 보면 ___ 일이 일어날 것이다" → 증거 점검 → 균형잡힌 사고.
- **체크리스트**: 시험 전날 수면·식사·소지품 ritual.
- **호흡 4-7-8** 시험 직전 모듈.
- **운동 권유 nudge**: 메타분석 근거를 학생에게 설명 ("주 2–3회 20분 가벼운 운동이 시험불안을 줄이는 증거가 있어요").

### 평가 지표
- Test Anxiety Inventory (TAI) 시험 전후
- 시험 당일 SUDS
- 수면·운동 self-report

---

## §5 자해·자살 위험 탐지

> 본 기능은 가장 안전 critical하여 별도 문서 `03_safety_risk_detection.md`에서 심층 다룸.

### 요약
- **데이터**: Krisenchat 1,348 세션 (14–25세), 전문가 3인이 C-SSRS로 라벨링.
- **모델**: XLM-RoBERTa → LSTM → MLP. Macro AUC **0.89**, ASE AUC 0.87.
- **연령 특이성**: 청소년(10–17세)은 **이전 시도 이력**이 가장 강력한 예측자 (OR 2.71). 청년기는 무망감/자해, 노년은 외로움. → **연령별 별도 가중치** 필요.
- **언어 신호 (SHAP)**: 1인칭 자기지시, 부정어, 자기비하, 절대화 언어, 고립.
- **임계치 권고**: SI 0.3–0.5, ASE 0.15–0.30.
- **원칙**: 모델은 인간 판단 보조, 자동 대응 단독 사용 금지.

상세는 §03 참조.

---

## §6 전문상담교사 연결 (Hybrid Escalation)

### 근거 문헌
- **Hybrid Model — Psychiatric Times**: 챗봇과 인간 임상가의 상호 보완을 강조. 인간만이 가능한 일과 챗봇만이 가능한 일을 분리.
- **Leora chatbot** (PMC10337342): "escalation pathways"를 디자인 단계부터 내장. 위기 신호 감지 시 인간 케어로 trial.
- **Evaluating Risk Progression in Mental Health Chatbots Using Escalating Prompts** (medRxiv 2023): 챗봇이 점차 강도 높은 위기 prompt에 어떻게 반응하는지 평가 — 우리 시스템 테스트 셋으로 활용 가능.
- **JMIR 메타분석 (e79850)**: 인간 통합 챗봇이 dropout 낮음.
- **Therabot RCT (NEJM AI 2024)**: 생성형 LLM 챗봇의 RCT, 안전 모니터링·crisis event 보고 포함 (상세는 fetch 실패, citation만 기록).

### 설계 원칙
1. **5단계 stepped care**:
   - **Tier 0**: 자가관리(체크인, CBT 활동)
   - **Tier 1**: 챗봇 코칭 (LLM + 룰)
   - **Tier 2**: 챗봇 → 학교 전문상담교사 비동기 메시지
   - **Tier 3**: 학교 전문상담교사 대면/화상 상담
   - **Tier 4**: 위(Wee)센터·정신건강복지센터·119 연계
2. **자동 escalation 조건**:
   - 위험 모델 SI ≥ 0.5 또는 ASE ≥ 0.3
   - 자해·자살 명시적 진술
   - 7일 연속 우울/불안 high
   - 학생 본인 요청
3. **인간 백업의 always-on 원칙**: 야간·휴일 위기에 대해 119/1393(자살예방상담전화) 자동 안내.
4. **에스컬레이션이 "벌"이 아니라 "도움"**: 학생이 위협으로 느끼지 않게 설계.

### 구현 권고
- **에스컬레이션 트리거 → 액션 매트릭스**:
  | 트리거 | 학생 화면 | 교사 알림 | 외부 |
  |--------|-----------|-----------|------|
  | SI 0.3–0.5 | 위로 + 자가관리 + 상담 옵션 | 다음 영업일 알림 | — |
  | SI 0.5–0.7 | 상담 강력 권유 + 즉시 연결 옵션 | 즉시 푸시 | — |
  | SI > 0.7 / ASE > 0.3 | 1393/129 자동 안내 + 보호자/교사 연결 | 즉시 전화 알림 | 자살예방상담전화 1393 |
  | 명시적 자해·자살 진술 | 동일 + 안전 계획 작성 | 즉시 전화 알림 | 1393 / 112 |
- **안전 계획(safety plan)**: Stanley & Brown 6단계를 한국 청소년 맞춤으로 적용.
- **교사 대시보드**: 위험 학생 리스트, 최근 대화 요약, 자동 알림 로그.

### 평가 지표
- escalation 정확도 (false negative 최소화 — 임계치 sensitivity 우선)
- 평균 escalation → 인간 접촉 시간
- 학생이 연결 후 후속 상담 참여율

---

## §7 상담 기록 요약

### 근거 문헌
- **MentalCLOUDS 벤치마크** (JMIR Mental Health 2024, e57306):
  - 191 세션, 11,543 utterance.
  - 3개 component 요약: **Symptom & History (SH), Patient Discovery (PD), Reflecting**.
  - 11개 LLM 비교. **MentalLlama**가 ROUGE-1 F1 30.86 (SH) / 30.95 (PD) / 39.52 (Reflecting)로 최고.
  - 전문가 평가 (n=5, 임상심리학·정신과 10년+) 6 parameter 0–2 척도:
    - Affective Attitude 1.12, Burden 1.33, Ethicality 1.42, Coherence 1.13, Opportunity Costs 0.98, **Perceived Effectiveness 0.90 (낮음)**.
  - Hallucination: 75–77% no, 13–18% minimal, 5–11% extensive.
  - 결론: "현 LLM은 임상 사용에 아직 신뢰 불충분". 자살·약물 등 중요 negative history 누락 위험.
- **Automated Clinical Problem Detection from SOAP Notes** (arxiv 2508.21803): Multi-agent LLM이 긴 SOAP 노트 처리. 장기 context 동적 요약.
- **Towards Richer AI-Assisted Psychotherapy Note-Making** (medRxiv 2025): 다차원 conversation 구조화 시도.
- **PsyCounAssist ASSR** (arxiv 2504.16573): GPT-4/DeepSeek로 세션 전사 → 감정 segment + 심리 marker → 표준 보고서.

### 설계 원칙
1. **세션을 통째로 요약하지 말 것**: aspect-based 요약 (SH / PD / Reflecting + 한국 맥락에서 **위험요인** / **개입 권고** 추가).
2. **인간 검수 필수**: 자동 요약은 draft. 전문상담교사가 final.
3. **Negative history 보존**: 자해·자살·약물·학교폭력 언급은 별도 highlight, 절대 누락 금지.
4. **Hallucination 최소화**: extractive + abstractive 하이브리드, 원문 인용 footnote.

### 구현 권고
- **6 aspect 구조**:
  1. 감정 상태 (체크인 데이터 + 대화에서 추론된 감정)
  2. 주 호소 (presenting issue)
  3. 위험요인 (자해/자살/학교폭력 — extractive로 원문 인용)
  4. 사용된 활동/개입
  5. 학생 자가 평가 (활동 후 SUDS, 통찰 진술)
  6. 다음 세션 권고
- **모델**: 1차로 GPT-4-class 또는 한국어 fine-tune된 MentalLlama 류. 한국어 임상 도메인 fine-tune 검토.
- **프롬프트 전략**: "다음 대화에서 위 6 aspect에 해당하는 내용을 추출하라. 원문에 없는 정보는 생성하지 마라. 위험 신호는 반드시 원문 그대로 인용하라."
- **검수 워크플로우**: 자동 요약 → 전문상담교사 검토/편집 → 학생 기록 저장.

### 평가 지표
- ROUGE-1/BERTScore vs 전문가 ground truth
- Hallucination 평가 (extensive < 5% 목표)
- Negative history 누락률 0% 목표
- 전문상담교사 편집 비율 (낮을수록 좋음)
- 세션 후 documentation 시간 절감
