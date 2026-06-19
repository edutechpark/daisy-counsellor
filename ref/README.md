# Counsellor — 학술 리서치 인덱스

> 비전: "초중고 학생이 언제든 안전하게 감정을 말할 수 있고, 위험 신호는 즉시 사람 상담으로 연결하는 AI 정서지원 상담교사"

본 디렉토리는 위 비전을 구현하기 위한 7개 핵심 기능을 학술 근거에 기반하여 설계하기 위한 문헌 리서치 결과물입니다. 작성일: 2026-06-14.

## 7개 핵심 기능
| # | 기능 | 주요 참고 문서 |
|---|------|----------------|
| 1 | 감정 체크인 | `02_feature_design.md` §1, `01_research_overview.md` |
| 2 | 스트레스·불안 완화 활동 | `02_feature_design.md` §2 |
| 3 | 친구관계 상담 | `02_feature_design.md` §3 |
| 4 | 시험불안 상담 | `02_feature_design.md` §4 |
| 5 | 자해·자살 위험 탐지 | `03_safety_risk_detection.md` (최우선) |
| 6 | 전문상담교사 연결 | `02_feature_design.md` §6 |
| 7 | 상담 기록 요약 | `02_feature_design.md` §7 |

## 문서 구성
1. **`01_research_overview.md`** — AI 정서지원 챗봇 학술 landscape, RCT 메타분석 결과, Woebot/Wysa/Tess/Therabot/트로스트 등 주요 시스템 분석
2. **`02_feature_design.md`** — 7개 기능별 문헌 근거 및 설계 권고사항
3. **`03_safety_risk_detection.md`** — 자해·자살 위험 탐지의 심층 분석 (C-SSRS, NLP 모델, 미성년자 가드레일)
4. **`04_korean_context_ethics.md`** — 한국 청소년 상담 맥락, 위(Wee) 시스템 연계, AI 기본법, 트로스트 등 한국 선행 서비스, 법적·윤리적 검토
5. **`05_architecture_recommendations.md`** — 종합 시스템 아키텍처 권고안, 개발 우선순위, 평가 지표
6. **`06_references.md`** — 전체 참고문헌 목록 (URL 포함)
7. **`07_competitor_landscape.md`** — 글로벌 3종(Woebot·Wysa·Tess) vs 한국 트로스트(티티) 비교 분석, 시장·규제 동향, 본 시스템 차별화 포지셔닝
8. **`08_ai_law_impact_assessment.md`** — AI 기본법 고영향 AI 영향평가, 의무 요건 매핑, 출시 전 체크리스트
9. **`09_clinical_advisory_runbook.md`** — 임상 자문 위원회 구성, 분기 검토 절차, incident response, 모델 drift 모니터링

## 핵심 한줄 요약 (Top-line takeaways)
- **효과는 작지만 일관됨**: 청소년 대상 AI 상담 챗봇 메타분석(2024–2025)은 우울·불안에 대해 소~중 효과크기를 일관되게 보고. 단, 대부분 18세 이상 표본.
- **하이브리드 모델이 정답**: 단독 배포는 안전·효과·지속성 모두 부족. AI는 분류·심리교육·자가관리, 인간 전문상담교사는 위기 개입·고난도 사례. Leora/Therabot 모델 참조.
- **위험 탐지는 단순 키워드를 넘어야**: Krisenchat 트랜스포머 모델(AUC 0.89) 수준이 학계 표준. C-SSRS 기반 라벨링 + 설명가능 AI 필수.
- **한국 청소년 특수성**: NAVER 지식iN RAG 연구가 family-peer-academic 상호연결성을 실증. 일반 영어권 챗봇 직수입은 실패 위험. 글로벌 챗봇(Woebot·Wysa·Tess) 모두 **공식 한국어 미지원**.
- **CSAM/Minor 보호**: Common Sense Media·APA·JED Foundation 모두 "교정 없는 일반 LLM은 청소년 정신건강 지원에 부적합"이라고 명시. 강력한 가드레일·온칼 인간 백업·연령 적합 디자인 필수.
- **규제 vs 시장의 긴장**: 가장 임상 근거가 강했던 Woebot조차 **2025-06 소비자앱 종료** (FDA 인허가 비용). B2B 학교 통합 모델이 본 프로젝트의 지속가능 경로 (`07_competitor_landscape.md` §7.6).
- **시장 갭**: 한국 트로스트(티티)는 성인 일반 + B2B EAP 중심, **K-12 학교 통합 전문 시스템 부재** — 본 프로젝트의 핵심 차별화 지점.

## 다음 단계 권고
`05_architecture_recommendations.md`의 "개발 로드맵" 섹션 참조. 핵심은:
1. **Phase 0 (안전 인프라 먼저)**: 위험 탐지 + 인간 escalation 파이프라인을 *첫 스프린트*에 구축.
2. **Phase 1 (체크인 + 심리교육)**: 가장 단순하고 안전한 기능부터.
3. **Phase 2 (CBT/마음챙김 활동)**: 모듈식 콘텐츠, 룰베이스 + LLM 하이브리드.
4. **Phase 3 (상담사 인계 + 기록 요약)**: 전문상담교사 도구로서.
