# counsellor frontend (Next.js · Phase 1)

학생/교사 UI MVP. 백엔드(`../backend`)가 `http://localhost:8000`에서 실행 중이어야 합니다.

## 페이지
| 경로 | 역할 |
|------|------|
| `/` | 랜딩 (학생/교사 진입) + AI 명시 + 데이터 정책 안내 |
| `/login` | 이메일·비밀번호 → JWT 저장 |
| `/checkin` | 일일 감정 체크인 (5+1 mood 슬라이더 + free_text) |
| `/activities` | 자가 자원 활동 (호흡·그라운딩·CBT·마음챙김) |
| `/resources` | 위기 자원 카드 (109 / 1388 / 117 / 119 / 112) — 비로그인 접근 가능 |
| `/teacher` | 전문상담교사 케이스 큐 (audit 기반 MVP) |

## 실행
```bash
cd frontend
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev
# http://localhost:3000
```

## 안전 디자인 결정 (UI 레벨)
- AI 명시: 모든 챗봇/체크인 화면 상단 배너 ("저는 AI 상담 도우미예요").
- 위기 자원 카드: 항상 footer에 노출, 한 번 탭으로 109/1388에 전화.
- 친구 시뮬레이션 금지: 아바타는 일반 아이콘, 친밀감 유도 색상·언어 회피.
- 데이터 정책 통지: 로그인 후 첫 진입 시 모달로 24h 가명화 정책 고지.

## 디자인 가드 (Phase 2)
- WCAG AA 색대비
- 한글 폰트 (Pretendard) 권장
- 학년대별 어휘 (초/중고)
