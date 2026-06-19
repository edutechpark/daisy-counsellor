# 01. AI 정서지원 챗봇 학술 Landscape

## 1.1 메타분석으로 본 효과 (2024–2025)

### Dove Press / JMDH — 80편 systematic review (2020–2025)
- PRISMA 가이드라인. 청소년 정신건강을 대상으로 한 챗봇 80편 종합 검토.
- 가장 빈번한 타깃: **우울·불안 증상**, CBT-기반 챗봇이 다수.
- 효과크기는 **소~중 (small-to-moderate)** 으로 보고. 증상 완화 또는 well-being 개선이 일관됨.
- 8 데이터베이스, 2014–2025년 RCT 포함, 15–39세 대상.

### JMIR (e79850, 2025) — RCT 메타분석
- 청소년·청년 대상 AI 챗봇 RCT 종합.
- 핵심 발견: **인간 어시스턴스를 통합한 3개 연구가 dropout율이 더 낮았음** → 인간 백업이 지속성에 결정적.

### Chatbot-Delivered Interventions Systematic Review (PMC12261465)
- 79.3%의 연구가 2021–2024년 발표. 분야 자체가 매우 최근.
- 양적 효과크기는 **소~중**, 지속성·관여도는 인간 백업과 dose-response 관계.

**시사점**: AI 챗봇은 첫 progress on mental health, 그러나 **단독 효능 한계 명확**. 우리 시스템은 단독이 아닌 학교 상담 인프라의 보조 도구로 설계해야 함.

## 1.2 주요 시스템 분석

### Woebot — CBT 챗봇의 reference 모델
- Fitzpatrick et al. (2017, JMIR Mental Health): 70명 18–28세 대상 2주 RCT.
- 자조 CBT 콘텐츠 vs NIMH ebook 통제군.
- 임상적으로 의미 있는 증상 감소.
- **FDA Breakthrough Device** 지정 (WB001, 산후우울).
- 후속: **W-GenZD (Woebot for Adolescents)** 미성년 외래 임상에서 feasibility/acceptability 검증.
- ⚠️ **2025-06 소비자앱 종료** — FDA 인허가 비용 부담으로 B2B 엔터프라이즈로 전환. 임상 근거와 시장 지속가능성의 긴장 사례. 자세한 시장·규제 분석은 `07_competitor_landscape.md` §7.6 참조.

### Wysa
- 광범위한 deployment, dose-response 보고: 주 2회+ 사용자가 PHQ-9 5점+ 감소.
- 하이브리드 NLP + ML 아키텍처.
- **FDA Breakthrough Device** 지정 (불안·우울).
- 10개 언어 지원 (영어·스페인·힌디·마라티·프랑스·독일·이탈리아·아랍·일본·브라질포르투갈) — **한국어 미지원**.

### Tess (현 Cass) — X2AI
- Fulmer et al. (2018, JMIR Mental Health): 대학생 대상 RCT, 우울·불안 유의 감소.
- 자유 대화형 (가장 열린 대화 스타일), CBT + 긍정심리학.
- SMS·WhatsApp·메신저 채널 (앱 불필요).
- 2024 Cass로 리브랜딩, B2B 임팩트 솔루션.
- 비교 분석 → `07_competitor_landscape.md`.

### 트로스트(티티) — 한국 선행 서비스
- 휴마트 → 넛지헬스케어 (2025 캐시워크 모회사 인수), 2015 출시.
- NAACL 2019 (KAIST 공동, ConvMFiT 모델) 학술 근거 — NLP 기술 측면.
- **의학적 RCT·FDA 인증 없음** — 임상 효능 근거 약함.
- 한국어 네이티브, 전문 상담사 연계 (감정스캐너·감정일기·마음정리보고서·심리검사·사운드테라피).
- 본 시스템(K-12 학교 통합)과 다른 포지셔닝: 트로스트는 성인 일반 소비자 + B2B EAP 중심.
- 자세한 비교는 `07_competitor_landscape.md`.

### Therabot — NEJM AI (2024)
- 생성형 LLM 기반 첫 대규모 RCT.
- (전문 fetch 실패; abstract 수준으로 우울/불안/섭식장애에서 유의한 효과 보고됨이 알려짐).

### CBT 챗봇 narrative review (JMIR Mental Health 2025, e78340) — 가장 풍부한 설계 가이드
**6가지 핵심 CBT 메커니즘**:
1. Cognitive restructuring (소크라테스식 질문)
2. Behavioral activation (활동 스케줄링)
3. Relaxation & mindfulness (호흡, 그라운딩)
4. Emotional expression & support
5. Self-monitoring & feedback (mood tracking)
6. Therapeutic alliance (공감 언어)

**3가지 아키텍처 분류**:
| 유형 | 예시 | 특성 |
|------|------|------|
| Rule-based | Woebot (초기), Tess | 안전성 높음, 유연성 낮음 |
| Hybrid | Wysa, Youper | NLP+ML+안전장치 |
| Generative | Therabot, Limbic Care | 자연스러우나 가드레일 필요 |

**핵심 권고**:
- 모듈형 vs 오픈엔디드 구조 양립 가능.
- Wysa의 dose-response (주 2회+ → PHQ-9 5점+ 감소)는 engagement nudging의 중요성을 보여줌.
- **생성형이라도 룰베이스 safeguard 필수** (특히 위기 감지).
- 심각도 별 분리: 경증~중등도만 챗봇 단독, 중증·자살사고는 인간 케어 플랜 통합.

## 1.3 한국 청소년 대상 LLM 연구 (PMC12086440, 2025)

NAVER 지식iN '청소년 사이버 상담실' 데이터 기반 RAG 시스템.

### 데이터
- 10년치(2014–2024) 크롤, 전처리 후 **3,874 case**.
- 감정 분포: 우울 2,352 / 스트레스 1,427 / 불안 1,070 / OCD 342.
- **공동발생 패턴**: 우울+스트레스 615회, 우울+불안 376회 — 단일 감정이 아닌 multi-stressor가 일반적.

### 아키텍처
- 임베딩: `all-MiniLM-L12-v2` (384d)
- 검색: FAISS, L2 거리, top-3 유사 사례
- 생성: GPT-4o mini

### 결과 (RAG vs Non-RAG)
| 지표 | RAG | Non-RAG |
|------|-----|---------|
| Relevance | 85.9% | 14.1% |
| Empathy | **96.0%** | 4.0% |
| Comprehensibility | 75.4% | 24.6% |
| Practicality | **96.2%** | 3.8% |

### 핵심 시사점 (우리 개발 직결)
- **한국 청소년의 주요 스트레서**: 가족관계, 또래 상호작용, 학업 압박 — 7개 기능 중 친구관계/시험불안과 직결.
- **RAG가 거의 모든 지표에서 압도적**: 단순 LLM 생성은 한국 청소년 맥락에서 실패. **사례 기반 검색 + 생성**이 우리 시스템의 backbone이어야 함.
- **Multi-stressor**: 가정 갈등 + 또래 스트레스가 동시에 발생하는 케이스를 단일 주제로 처리하면 부적합.
- **한계**: 단일 플랫폼 데이터, multi-turn 부재 → 우리 시스템은 multi-turn 대화 필수.

## 1.4 PsyCounAssist (arxiv 2504.16573, 2025) — 종합 보조 시스템

상담사 보조용 풀사이클 AI. 3개 모듈:

1. **REP (Real-time Emotion Prediction)**
   - 멀티모달: 음성(Emotion2Vec) + PPG (웨어러블)
   - Decision-level fusion, speech-only/PPG-only/combined 모드
   - Random Forest로 F1 0.957–0.964 (n=30 파일럿)
   - 로컬 처리(프라이버시)

2. **ASSR (Automated Structured Session Reporting)**
   - GPT-4 / DeepSeek 기반 세션 전사·구조화 요약
   - 감정적으로 두드러진 segment + 심리 marker 추출
   - 세션 컨텍스트 / 진행 / 후속 권고 표준 리포트

3. **PFS (Personalized Follow-up Support)**
   - 이전 세션 요약과 감정 추이에 conditioned된 follow-up 메시지
   - CBT 또는 지지적 상담 paradigm 정렬

### 우리 시스템에 직접 활용 가능
- **ASSR 프레임워크**: 우리의 기능 7 (상담 기록 요약)에 거의 그대로 적용 가능.
- **PFS**: 학생-챗봇 간 다일정/다세션 연속성에 적합.
- **REP**의 PPG는 K-12 학교 현장에서 비현실적 → **텍스트 기반 감정 분류로 대체** 필요.
- 적응 요구: 한국어/문화 데이터 fine-tune, 미성년자 적합 alert, PIPA 준수.

## 1.5 안전성·청소년 부적합 경고 (Common Sense Media, APA, JED)

**Common Sense Media (2024–2025)**:
- 주요 일반 LLM 챗봇(ChatGPT, Gemini, Claude 등)이 **청소년 정신건강 지원에 부적합**.
- 정신건강 distress 신호를 탐지하지 못함.
- 신체 건강 설명에 치우치고 정신건강 신호를 무시.
- 전문가 연결이 시급한 상황에서 일반적 조언 계속 제공.

**APA 권고 (2025, 상원 증언)**:
- 청소년 발달에 grave risk.
- 사용자 데이터 기본 anonymize.
- 청소년 대상 친구/친밀/치료 시뮬레이션 기능 **금지**.
- Pre-deployment psychological harm testing 의무화.

**JED Foundation**:
- 24시간 내 자동 anonymize (보호자 동의 시 예외).
- 미성년자 대상은 최고 수준 프라이버시 default.
- "친구처럼 행동하는" agreeableness 디자인 위험.

**소송 위협**:
- 미국 내 다수 lawsuit: 챗봇이 자해·자살·성적·폭력 콘텐츠를 미성년자에게 unlawfully 권장.
- 우리 시스템은 처음부터 이 위험을 design constraint로 다뤄야 함.

## 1.6 다음 챕터 연결
- 7개 기능별 상세 설계 → `02_feature_design.md`
- 위험 탐지 심층 → `03_safety_risk_detection.md`
- 한국 맥락·법령 → `04_korean_context_ethics.md`
