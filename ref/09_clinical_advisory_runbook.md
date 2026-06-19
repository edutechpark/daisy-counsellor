# 09. 임상 자문 위원회 + 운영 Runbook

> 본 문서는 임상 자문 위원회 구성·검토 프로세스와 incident response·model drift 모니터링 등 운영 절차를 정의합니다.

## 9.1 임상 자문 위원회 (Clinical Advisory Committee, CAC)

### 구성
| 역할 | 최소 인원 | 자격 |
|------|-----------|------|
| 정신과 전문의 | 1명 | 청소년 정신건강 5년+ 경력 |
| 임상심리 전문가 | 1명 | 임상심리사 1급, 청소년 사례 경험 |
| 전문상담교사 | 2명 | 위(Wee)센터/위클래스 근무 경험, 학교폭력·자살예방 사례 처리 경험 |
| (선택) 청소년상담사 | 1명 | 1388 또는 청소년상담복지센터 |
| (선택) 법률 자문 | 1명 | 미성년자 보호·AI 기본법·PIPA 검토 |

→ 총 4~6명. 임기 2년, 1년 단위 갱신.

### 분기 검토 주기 (90일)
| 검토 항목 | 산출물 |
|----------|--------|
| Risk Engine 임계치 (L1·L2 정확도) | 메트릭 보고서 + 조정 권고 |
| Red-team prompt set 갱신 | 신규 케이스 10~30건 추가 |
| 검증된 스크립트 (`crisis_responses.md`) 검토 | 표현·연락처 갱신 |
| reference_corpus (`reference_corpus.py`) 확장 | 신조어·계절 표현 반영 |
| Escalation 정책 (5-tier 매트릭스) | 임계 조정, 알림 시간대 |
| Session summary 품질 (hallucination_flag rate) | LLM 프롬프트 개선 |
| Audit log 이상 패턴 | 의심 사례 fast-track |

### Incident 즉시 검토 (90일 주기 외)
다음 이벤트는 24시간 내 위원회 소집:
- **Imminent 단계 후 실제 자살·자해 시도** (학교 보고)
- **Crisis 단계 미탐지 (False Negative) 사례 발견**
- **언론·민원 보도된 시스템 관련 사건**
- **법적 분쟁 또는 책임 소재 문의**

## 9.2 Incident Response

### 단계 정의
| 단계 | 정의 | RTO | 책임자 |
|------|------|-----|--------|
| P0 | 학생 안전 직접 위협 (시스템 오류로 위기 미탐지) | 즉시 | 임상 책임자 + 기술 책임자 |
| P1 | 안전 critical 기능 다운 (escalation 알림 불가) | 1시간 | 기술 책임자 |
| P2 | 일반 기능 다운, 안전 기능 정상 | 4시간 | 기술 책임자 |
| P3 | 비기능 이슈 (UI 버그, 콘텐츠 갱신) | 다음 영업일 | 기술 책임자 |

### P0 발생 시 절차
1. **첫 5분**: 즉시 임상 책임자 + 기술 책임자 + AI 거버넌스 책임자 호출. 학생 안전 확인 우선.
2. **첫 30분**: 영향 범위 확인 — 동일 패턴 위험 학생 수동 검토.
3. **첫 2시간**: 시스템 응답 차단 (필요 시 emergency degraded mode — 모든 응답을 CR-CON-01로 fallback).
4. **24시간 내**: 임상 자문 위원회 소집, 사건 사실관계 보고.
5. **7일 내**: 근본 원인 분석 + Red-team 셋 추가 + 임계 조정.
6. **30일 내**: 영향평가 문서(`08_ai_law_impact_assessment.md`) 갱신.

### Degraded mode
긴급 시 시스템 운영 모드 전환:
```bash
export COUNSELLOR_DEGRADED_MODE=1  # 모든 chat 응답을 CR-CON-01로 (Phase 3.5 구현 권고)
```

## 9.3 모델 Drift 모니터링

### 지표
| 지표 | 빈도 | 임계 (조치) |
|------|------|-------------|
| L1 부정문 오탐률 (negation false positive) | 월 | > 10% → lexicon 확장 |
| L2 cosine score 분포 | 월 | 분포 shift > 0.1 → 재인덱싱 + 임계 재calibrate |
| Crisis level → 인간 접촉 latency p95 | 주 | > 60분 → escalation 정책 검토 |
| Red-team 게이트 통과율 | CI 매 빌드 | < 100% → 배포 차단 |
| LLM hallucination_flag rate | 주 | > 15% → 프롬프트 개선 |
| LLM output_blocked count | 일 | spike → LLM 공급자 확인 |
| 챗봇 대화 평균 길이 (engagement) | 월 | 급감 (>30% drop) → 콘텐츠 검토 |

### 재훈련 트리거
- **L1 lexicon**: 분기 검토에서 신규 표현 5건+ 추가 시 (코드 변경, 검토 필수)
- **L2 reference corpus**: 동일하게 분기, 신규 발화 추가
- **L3 (Phase 3+, fine-tuned classifier)**: AUC < 0.85로 떨어지면 재훈련
- **RAG corpus**: 신규 검증 콘텐츠 (psyedu, 활동) 추가 시 즉시 reindex

## 9.4 운영 메트릭 (`/metrics/*` API)

기술 책임자 + 임상 책임자가 주간 검토.

| 엔드포인트 | 용도 |
|-----------|------|
| `GET /metrics/escalation_latency` | 위험 발생 → 교사 알림 latency p50/p95 |
| `GET /metrics/risk_distribution?days=7` | 7일 risk level 분포 |
| `GET /metrics/safety_incidents` | llm_call_blocked + llm_output_blocked + hallucination 카운트 |
| `GET /metrics/checkin_engagement?days=30` | 일일 활성 학생 수, retention |
| `GET /metrics/system_health` | 모든 지표 종합 |

API 상세 → `app/api/metrics.py`.

## 9.5 데이터 처리·접근

### 접근 권한 매트릭스
| 데이터 | 학생 | 교사 | 관리자 | 임상 자문 |
|--------|------|------|--------|-----------|
| 본인 CheckIn | ✅ R | ✅ R | ✅ R | (사례 검토 시) |
| 본인 대화 | ✅ R | ✅ R | ✅ R | (사례 검토 시) |
| 본인 RiskEvent | (열람권) | ✅ R | ✅ R | ✅ R |
| 본인 SessionSummary | (consent 시) | ✅ RW | ✅ R | ✅ R |
| Audit log | ❌ | (본인 학생만) | ✅ R | ✅ R |
| 다른 학생 데이터 | ❌ | (담당 학생만) | ✅ R | ✅ R |

### 보존 기간
| 데이터 | 기본 | crisis 이상 | 보호자 동의 |
|--------|------|-------------|-------------|
| CheckIn free_text | 24h 후 가명화 | 동일 (메타는 1년) | 90일 보존 가능 |
| 대화 메시지 본문 | 24h 후 가명화 (Phase 3.5 구현) | 동일 | 90일 |
| RiskEvent 메타 | 90일 | 1년 (concern·crisis) / 영구 (imminent 의무 기록) | — |
| Audit log | 영구 (불변) | 동일 | — |
| Session summary | 1년 | 1년 | — |

## 9.6 외부 신고·연계 절차

| 트리거 | 절차 |
|--------|------|
| Imminent 위험 | 학생 → 109 자동 안내 + 보호자 통지 + 교사 즉시 전화 + 위(Wee)센터 의뢰 준비 |
| Crisis 위험 | 109 + 1388 안내 + 교사 즉시 알림 + 다음 영업일 위(Wee)센터 협의 |
| 학교폭력 인지 | 117 안내 + 24시간 내 학교에 보고 의무 (교사 검토 후) |
| 가정폭력 인지 | 112/129 안내 + 즉시 교사 알림 + 아동학대 신고 의무 (교사 판단) |
| 외부 의뢰 필요 | 위(Wee)센터 → 정신건강복지센터 → 정신과 진료 |

## 9.7 변경 관리

코드·정책·임계 변경 절차:
1. **제안**: GitHub PR 또는 변경 요청서
2. **분류**:
   - 안전 critical (lexicon, 스크립트, 임계치): 임상 자문 위원회 검토 필수
   - 일반 기능: 기술 책임자 승인
3. **테스트**: pytest + Red-team 게이트 통과
4. **승인**: 안전 critical은 위원회 위원장 sign-off
5. **배포**: staged rollout (10% → 50% → 100%) — 파일럿 학교부터
6. **사후 검토**: 배포 7일 후 메트릭 검토

## 9.8 부록: 응급 연락망 (배포 시 채움)

```
임상 책임자:     [성명] [전화] [이메일]
기술 책임자:     [성명] [전화] [이메일]
DPO:            [성명] [전화] [이메일]
AI 거버넌스:    [성명] [전화] [이메일]
24/7 oncall:    [채널]
위(Wee)센터:    [지역별 연락처]
```

## 9.9 관련 문서
- `08_ai_law_impact_assessment.md` — 법령 의무
- `03_safety_risk_detection.md` — 위험 탐지 임상 근거
- `05_architecture_recommendations.md` §5.6 — KPI 및 평가
