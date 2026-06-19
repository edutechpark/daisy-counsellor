# 07. 경쟁·선행 시스템 비교 분석

> 글로벌 3종 (Woebot · Wysa · Tess) + 한국 트로스트(티티)의 실서비스 분석. 원자료: `정신건강챗봇_비교분석.md` (출처: dpsylab 외, 조사일 2026-06-14). 본 문서는 학술 landscape(`01_research_overview.md`)에 누락된 *실서비스 운영·규제·시장* 측면을 보완합니다.

## 7.1 한눈에 보는 4대 챗봇

| 챗봇 | 운영사 / 국가 | 출시 | 핵심 정체성 | 현재 상태 (2026-06) |
|------|--------------|:---:|------------|----------------------|
| **Woebot** | Woebot Health 🇺🇸 | 2017 | CBT·DBT·IPT 자동화 | ⚠️ **소비자앱 종료(2025.6)** → B2B 전환 |
| **Wysa** | Touchkin 🇮🇳 | 2016 | 챗봇 + 셀프케어 도구 하이브리드 | ✅ 운영 중 (10개 언어 확장) |
| **Tess (Cass)** | X2AI → Cass 🇺🇸 | 2017 | 자유 대화형 메시징 챗봇 | ✅ 운영 중 (Cass 리브랜딩) |
| **트로스트(티티)** | 휴마트 → 넛지헬스케어 🇰🇷 | 2015 | 전문상담 연계형 한국 멘탈케어 | ✅ 운영 중 (2025 캐시워크 모회사 인수) |

## 7.2 대화 방식·기술

| 챗봇 | 대화 스타일 | AI 기술 | AI 비중 |
|------|-------------|---------|:---:|
| Woebot | 버튼 선택식 (닫힌 대화) | 규칙기반 + 제한적 NLP | 높음 (안전성 우선) |
| Wysa | 하이브리드 | 사전작성 스크립트 + 적응형 NLP | 높음 |
| Tess | 자유 대화 (가장 열림) | 감정 분석·학습형 대화 AI | 매우 높음 |
| 트로스트 | 감정스캐너·챗봇 보조 | 딥러닝·NLP (ConvMFiT, NAACL 2019) | 보조적 (사람 중심) |

→ `01_research_overview.md` §1.2의 "Rule-based / Hybrid / Generative" 3분류와 정합:
- Rule-based: Woebot (초기)
- Hybrid: Wysa, 트로스트
- Generative: Tess 일부 영역

## 7.3 치료 기법·기능

| 챗봇 | 치료 기법 | 주요 기능 |
|------|-----------|----------|
| Woebot | CBT + DBT + IPT 다중 모달리티 | 주제별 프로그램, 기분 추적, 심리교육 |
| Wysa | CBT 중심 | 명상·요가·호흡·CBT 워크북·수면, 유료 인간코치 연계 |
| Tess | CBT + 긍정심리학 | SMS·WhatsApp·메신저 기반 대화 개입 |
| 트로스트 | 상담학 기반 + 자가검사 | 감정스캐너, 감정일기, 마음정리보고서, 심리검사, 사운드테라피, **전문 상담사 연계** |

→ 우리 시스템(`02_feature_design.md`) 기능 1·2·3·4·6과 거의 1:1 대응. 트로스트의 "전문상담사 연계"는 우리 §6 (hybrid escalation)과 동일한 설계.

## 7.4 임상 근거 — 가장 중요한 차별점

| 챗봇 | 임상·학술 근거 | 규제 인증 |
|------|---------------|----------|
| Woebot | RCT 다수 (2017 우울 감소, 2023 청소년 비열등성) | **FDA Breakthrough Device** (WB001, 산후우울) |
| Wysa | peer-reviewed 다수 | **FDA Breakthrough Device** (불안·우울) |
| Tess | RCT (Fulmer et al. JMIR Mental Health 2018, 대학생 우울·불안 ↓; 아르헨티나 RCT) | — |
| 트로스트 | **NAACL 2019** (KAIST 공동, ConvMFiT), 정부 R&D·특허 | — (의학적 RCT·FDA 없음) |

⚠️ **핵심 구분**: 글로벌 3종 = **임상 효능(RCT/FDA)** 근거 / 트로스트 = **NLP 기술** 근거.
기술 우수성 ≠ 치료 효과의 임상 증명.

→ `02_feature_design.md` §평가 지표의 PHQ-A/GAD-7·SUDS 측정이 본 시스템에도 필수. 단순 만족도 조사로는 불충분.

## 7.5 접근성·언어

| 챗봇 | 채널 | 지원 언어 | 한국어 |
|------|------|----------|:---:|
| Woebot | 전용 앱 (종료됨) | 영어 | ❌ |
| Wysa | 앱 | 영어·스페인·힌디·마라티·프랑스·독일·이탈리아·아랍·**일본**·브라질포르투갈 (10종) | ❌ |
| Tess | SMS·WhatsApp·메신저 (앱 불필요) | 다국어 표방 | △ (미확인) |
| 트로스트 | 앱·웹 + 캐시워크 연동 | **한국어 네이티브** | ✅ |

→ 글로벌 3종 모두 **공식 한국어 미지원**. 직수입은 비현실적 — `04_korean_context_ethics.md` §4.5(한국어·문화 적합성)의 결론 재확인.

## 7.6 비즈니스 모델·2025 동향

| 챗봇 | 수익 모델 | 2025 동향 |
|------|-----------|----------|
| Woebot | B2C → **B2B 엔터프라이즈** | FDA 규제 비용 부담으로 소비자앱 철수, 보험사·의료기관 대상 전환 |
| Wysa | 프리미엄(무료+유료 코치) | 다국어 6종 추가, AI 안전성 이니셔티브 |
| Tess | B2B 임팩트 솔루션 | Cass로 리브랜딩 |
| 트로스트 | B2C 유료상담 + **B2B EAP** | **넛지헬스케어(캐시워크) 인수**, '넛지 EAP' 출범, 캐시워크 연동 |

→ 학교 도입 모델(B2B 교육청 채널)이 트로스트·Woebot 동향과 정합. 우리 시스템도 단순 학생 직접 배포보다 **위(Wee) 인프라 통합 B2B**가 지속가능.

## 7.7 종합 인사이트

### ① 두 갈래의 진화 방향
- **글로벌**: "AI 단독 치료제(SaMD)" 지향, 임상·규제 근거 확보 집중 (FDA Breakthrough)
- **트로스트(한국)**: "플랫폼·유통·B2B 통합형", 전문가 상담 + 대중 접근성

### ② 규제의 무게 — 가장 큰 교훈
- **Woebot 사례**: 가장 과학적 근거가 강했던 챗봇조차 FDA 인허가 비용으로 소비자앱 종료(2025-06).
- 임상 근거와 시장 지속가능성의 긴장.
- 본 시스템 시사점: `04_korean_context_ethics.md` §4.3 — 의료기기 분류 회피("심리교육·자가관리·교사 보조" 포지셔닝)가 단기 합리, 단 안전 보증·임상 검증은 *그래도* 동급 수준으로 진행 필요.

### ③ 한국 시장 시사점
- 글로벌 챗봇 → 언어·임상 한국화 장벽 높음.
- 트로스트 → 임상 효능 근거 약하지만 **한국어·전문가 연계·캐시워크 트래픽**으로 차별화.
- 향후 비대면 진료 연계 (검사 → 상담 → 진료) 확장 가능성 — 우리 시스템도 위(Wee)센터 → 정신건강복지센터 의뢰 워크플로우와 정합.

### ④ 챗봇 선택 가이드 (원자료)
- 임상 근거 최우선 → Wysa
- 자연스러운 대화 → Tess (Cass)
- 한국어·전문가 상담 → 트로스트

## 7.8 본 시스템(counsellor)의 포지셔닝 — 차별화 전제

비교 결과를 본 프로젝트(`Counsellor`)의 설계 선택에 매핑:

| 영역 | 시장 갭 | 본 시스템 대응 |
|------|---------|----------------|
| 한국어 미성년자 | 글로벌 3종 모두 미지원, 트로스트는 성인 중심 | **K-12 학생 한국어 특화** + 위(Wee) 인프라 |
| 임상 근거 | 트로스트 약함, Woebot 강하지만 종료 | C-SSRS 라벨링·Krisenchat 복제 (`03_safety_risk_detection.md`) — 안전 근거를 처음부터 |
| 학교 통합 | 모두 일반 소비자/EAP 시장 | **학교 전문상담교사 도구**로 명시 (B2B 교육) |
| 위험 탐지 | Wysa는 기본 키워드, Woebot은 룰베이스 | **L1+L2+L3 cascade** (구현 완료) |
| 친구 시뮬레이션 | dpsylab은 "친밀한 관계 = 치료" 주장, Tess가 가장 근접 | ⚠️ APA/CSM/JED는 **미성년 친구 시뮬레이션 금지** — 본 시스템은 *명시적 AI* 원칙 (`04 §4.6`) 채택 |

### ⚠️ 핵심 설계 긴장 (dpsylab vs APA)

dpsylab의 핵심 메시지: "챗봇과의 친밀한 관계(우정) 자체가 치료 효과" (Tess가 이 방향에 가장 근접).

**그러나 미성년자 대상에서는 정반대 권고가 학계 합의**:
- Common Sense Media (2025): 친구·치료자 시뮬레이션 디자인이 청소년에게 false therapeutic relationship 형성 → 위험.
- APA (2025 상원 증언): "youth 대상 친구/친밀/치료 시뮬레이션 기능 금지" 권고.
- JED Foundation: 미성년자 대상 parasocial 의존성 차단 필수.

**본 시스템의 결정 (`04_korean_context_ethics.md` §4.6, `app/guardrails/system_prompt.md`)**: 친구 시뮬레이션 **금지**. 매 대화 첫 turn에 "저는 AI 상담 도우미예요" 명시. 친밀감 시뮬레이션 디자인 차단.

이 결정은 dpsylab의 성인 대상 인사이트와 충돌하나, K-12 보호 우선 원칙에 따라 의도적으로 trade-off한 것임.

## 7.9 인용
원자료 출처:
- dpsylab: https://dpsylab.com/mental-health-chatbots-friendship/
- Woebot 종료: https://hlth.com/insights/news/woebot-health-is-shutting-down-its-app-2025-04-28
- Woebot STAT: https://www.statnews.com/2025/07/02/woebot-therapy-chatbot-shuts-down-founder-says-ai-moving-faster-than-regulators/
- Wysa 다국어: https://blogs.wysa.io/blog/company-news/wysa-launches-multilingual-capabilities-to-broaden-access-to-mental-health-support-globally
- Tess RCT (JMIR Mental Health 2018): https://mental.jmir.org/2018/4/e64/
- 트로스트 NAACL 2019: https://aclanthology.org/N19-1148/
- 넛지헬스케어 인수: https://www.etnews.com/20250402000072
