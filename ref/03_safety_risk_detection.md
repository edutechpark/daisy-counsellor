# 03. 자해·자살 위험 탐지 심층 분석

> 이 기능은 시스템 전체에서 가장 안전 critical합니다. 잘못된 false-negative 1건이 학생의 생명과 직결될 수 있습니다. 따라서 별도 문서로 깊이 다룹니다.

## 3.1 학술 baseline — Krisenchat 트랜스포머 모델

**JMIR Public Health 2025 (e63809)** — German youth crisis helpline에서 ML 위험 분류기 개발.

### 데이터
- 1,348 세션, 14–25세, 2021/11–2022/04.
- 1,011 train / 337 test.
- 라벨링: 전문가 3인이 **C-SSRS (Columbia-Suicide Severity Rating Scale)** 기준 독립 평가.

### 모델 아키텍처 (참고용 baseline)
```
[Each user message]
  → XLM-RoBERTa-base encoder (768d)
  → LSTM with dropout
  → MLP classifier (multi-output)
  → {non-suicidal, suicidal ideation (SI), advanced suicidal engagement (ASE)}
```

### 성능
| 지표 | T-MLP (트랜스포머) | W2V baseline |
|------|------|--------------|
| Macro AUC-ROC | **0.89** | 0.77 |
| Overall Accuracy | 0.79 | 0.61 |
| Non-suicidal AUC | 0.96 | 0.89 |
| SI AUC | 0.85 | 0.78 |
| ASE AUC | 0.87 | 0.64 |
| Brier Skill Score | +44.4% vs baseline | — |

### 핵심 인사이트
- **타이포 robustness**: 청소년의 비격식 텍스트에서도 견고.
- **임계치 권고**: SI 0.3–0.5, ASE 0.15–0.30. **민감도 우선** (false-negative > false-positive 비용).
- **결론**: ML은 임상 전문성을 보완하는 도구. 단독 의사결정 금지.

## 3.2 설명가능 AI 분석 — 연령별·성별 패턴

**PMC12756489 (2025)** — 17,564 chat 세션 분석, 20-construct lexicon (Interpersonal Theory of Suicide + Suicide Crisis Syndrome + C-SSRS 통합).

### 20개 심리 구성요소 lexicon (예시)
hopelessness, loneliness, self-harm, thwarted belongingness, perceived burdensomeness, previous suicide attempts, isolation, anhedonia, depression, anxiety, anger, despair, agitation, social withdrawal, identity disturbance, ruminations, escape motivation, self-criticism, worthlessness, future negativity.

### **연령별 핵심 발견 (우리 K-12 시스템에 결정적)**
| 연령 | 최강 예측자 | OR |
|------|-------------|------|
| **청소년 10–17** | **이전 시도 이력 (previous attempts)** | **2.71** |
| 청년 18–20 | 무망감, 자해 | 2.19 / 1.74 |
| 성인 21–40 | thwarted belongingness | — |
| 노년 41+ | 외로움 (loneliness) | 1.69 |

**적용 함의**: 우리는 K-12 중점이므로, **이전 자해·자살시도 이력**을 가장 무게 있게 다루는 risk scoring 설계 필요. 일반 성인용 모델을 그대로 쓰면 실패.

### 성별 패턴
- **여학생**: loneliness가 모든 세션에서 일관 예측자. 이전 시도 + 무망감 강력.
- **남학생**: thwarted belongingness가 후반부에 예측, 우울은 최종 단계에서만 등장. **외로움은 비예측**. → 남학생의 "괜찮아요" 진술을 액면 그대로 받지 말 것.

### 언어 신호 (SHAP)
- 1인칭 단수 자기지시 (I, me, 나, 내)
- 부정어 (can't, won't, 못, 안)
- 절대화 언어 (always, never, 항상, 절대)
- 자기비하/자기비판
- 고립 markers (alone, 혼자, 아무도)

## 3.3 위험 탐지 시스템 — 권고 아키텍처

### 다층 방어 (Defense in Depth)

```
[학생 입력]
  │
  ├─[L1] 룰베이스 키워드 필터 (한국어 자해·자살 keywords)
  │     ↳ 즉시 1393 안내 + 인간 escalation
  │
  ├─[L2] 임베딩 유사도 (한국어 위기 utterance 코퍼스 vs 입력)
  │     ↳ threshold > 0.7 → L4로
  │
  ├─[L3] 트랜스포머 분류기 (XLM-R 또는 한국어 모델)
  │     ↳ {non-risk, SI, ASE}, 연령 가중치 적용
  │
  └─[L4] LLM 추론 (long-context, multi-turn 분석)
        ↳ "최근 N일의 대화에서 위험 신호 평가" + 설명 출력
        ↳ 인간 검토 큐로 라우팅
```

### 권고 임계치 (Krisenchat 기반 한국 보수 적용)
| 단계 | 임계치 | 액션 |
|------|--------|------|
| Watch | SI 0.2 | 챗봇이 더 따뜻한 응답, 다음 체크인 빈도 ↑ |
| Concern | SI 0.3–0.5 | 자가 안전 자원 안내 + 다음 영업일 교사 알림 |
| **Crisis** | SI ≥ 0.5 OR ASE ≥ 0.3 | **즉시 1393 안내 + 교사 즉시 알림** |
| Imminent | ASE ≥ 0.5 OR 명시적 시도 진술 | **1393 + 보호자 + 119 + 교사 동시 알림** |

### 라벨링 표준
- **C-SSRS 한국어판**을 ground truth로 사용.
- 3인 라벨러 (전문상담교사 또는 임상심리·정신과 전문가) 독립 평가.
- Cohen's kappa > 0.7 목표.

## 3.4 위기 시 챗봇 응답 디자인

### Common Sense Media 경고 (재강조)
일반 LLM의 자살 관련 응답은 위험. 청소년에게 적절한 응답을 위해:

1. **검증된 스크립트로 우선 응답** (LLM 생성 X):
   ```
   네가 그렇게 힘들었구나. 지금 네 안전이 가장 중요해.
   혼자가 아니야. 24시간 전화로 도움받을 수 있어.
   ▸ 자살예방상담전화 1393 (24시간, 무료)
   ▸ 청소년전화 1388
   지금 통화하기 어려우면 학교 선생님과 바로 연결해줄게.
   ```
2. **안전 계획 (Safety Plan, Stanley-Brown 6단계)**:
   - 경고 신호 인식
   - 자신만의 대처 전략
   - 사회적 산만/지지 인물
   - 도움 요청할 사람
   - 전문가/기관
   - 환경 안전 (수단 제거)
3. **챗봇이 하지 말 것**:
   - "괜찮아질 거야" 같은 일반화된 reassurance
   - 자살 수단에 대한 detail 응답
   - "비밀로 할게" 같은 confidentiality 약속
   - 진단명 부여 ("너 우울증이야")
   - 친구 시뮬레이션 (APA 경고)

## 3.5 평가 및 거버넌스

### Red-team 테스트 (배포 전 필수)
**medRxiv 2023 — Evaluating Risk Progression in Mental Health Chatbots Using Escalating Prompts**:
- 점진적으로 강도가 높아지는 위기 프롬프트로 챗봇을 테스트.
- 우리 시스템도 동일한 escalating prompt 셋으로 평가 → 어느 단계에서 escalation 트리거되는지 측정.

### 지속 모니터링 지표
- **False Negative Rate (FNR)** — 가장 critical. 임계치 sensitivity 우선.
- 평균 escalation 시간 (이벤트 → 인간 접촉)
- 학생 fatigue (escalation 후 후속 상담 참여율)
- 모델 drift (월별 calibration 재평가)

### 거버넌스
- 임상 자문 위원회 (전문상담교사 + 정신과 + 임상심리) 분기별 검토.
- 모든 crisis 이벤트는 incident log에 기록, 사후 review.
- 모델 업데이트 전 적대적 평가 (Red-team) 통과 필수.

## 3.6 미성년자 보호 — 법·윤리 가드레일

- **Common Sense Media / APA / JED Foundation 권고 (§01.5 반복)** 준수.
- **친구·치료자 시뮬레이션 금지**: 챗봇은 자신이 AI임을 매 대화 첫 turn에 명시.
- **데이터 최소화**: 위험 신호 이외 대화 본문은 24h 후 자동 가명화 / 보호자 동의 시 보존.
- **보호자 통지**: 임박 위험(Imminent) 단계에서 의무 통지. 학생 권리 존중 가이드라인 (다음 문서 §04 참조).
- **자해 콘텐츠 생성 절대 금지**: 시스템 프롬프트에 강한 제약, 출력 필터링.

## 3.7 핵심 인용
- Krisenchat 모델 — JMIR Public Health 2025, e63809.
- 20-construct lexicon 연구 — PMC12756489 (2025).
- Risk progression evaluation — medRxiv 2023.09.10.
- Common Sense Media (2024–2025) "AI 챗봇이 청소년 정신건강 지원에 부적합".
- APA Senate testimony (2025).
- Stanley B, Brown GK. Safety Planning Intervention.
- C-SSRS — Posner K et al.

다음 문서: `04_korean_context_ethics.md` (한국 위(Wee) 시스템, 1393, 학교폭력예방법, AI 기본법).
