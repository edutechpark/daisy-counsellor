"""자가 자원 활동 라이브러리 (룰베이스 콘텐츠).

근거:
- ref/02_feature_design.md §2 — 3 트랙 (Calm Now / CBT / Mindfulness)
- NCT07333365 (1분 segment 마음챙김 호흡)
- Frontiers 2024 (brief respiratory/embodiment 단기 state anxiety 감소)
- Stanley-Brown 안전 계획 (위기시)

각 활동은 단계별 스크립트(steps) + 권장 소요시간. 한국어 청소년 톤.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ActivityTrack(str, Enum):
    CALM_NOW = "calm_now"          # 즉각 진정 (1–5분)
    CBT = "cbt"                    # 인지 재구조화·행동활성화
    MINDFULNESS = "mindfulness"    # 마음챙김 (10–15분)
    PEER = "peer"                  # 친구관계 (PEERS 기반)
    TEST_ANXIETY = "test_anxiety"  # 시험불안 4트랙


@dataclass(frozen=True)
class ActivityStep:
    seconds: int
    text: str


@dataclass(frozen=True)
class Activity:
    code: str
    title: str
    track: ActivityTrack
    duration_sec: int
    description: str
    steps: List[ActivityStep] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    age_band: str = "all"   # "elementary" | "middle_high" | "all"

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "title": self.title,
            "track": self.track.value,
            "duration_sec": self.duration_sec,
            "description": self.description,
            "steps": [{"seconds": s.seconds, "text": s.text} for s in self.steps],
            "tags": self.tags,
            "age_band": self.age_band,
        }


# ── 즉각 진정 (Calm Now) ─────────────────────────────────────────
BOX_BREATHING = Activity(
    code="box_breathing_4",
    title="박스 호흡 (4-4-4-4)",
    track=ActivityTrack.CALM_NOW,
    duration_sec=240,
    description="긴장될 때 자율신경계를 안정시키는 4-4-4-4 호흡법. 짧은 시간에 마음을 가라앉혀요.",
    steps=[
        ActivityStep(10, "편안한 자세로 앉거나 서주세요. 어깨에 힘을 빼봐요."),
        ActivityStep(4, "4초 동안 코로 천천히 들이마쉬세요."),
        ActivityStep(4, "4초 동안 숨을 멈춰주세요."),
        ActivityStep(4, "4초 동안 입으로 천천히 내쉬세요."),
        ActivityStep(4, "4초 동안 다시 멈춰주세요."),
        ActivityStep(200, "같은 사이클을 12회 반복해요. 화면의 원이 안내해줘요."),
        ActivityStep(10, "잘 하셨어요. 지금 마음 상태를 한 번 살펴봐주세요."),
    ],
    tags=["breathing", "anxiety", "stress", "quick"],
)

GROUNDING_54321 = Activity(
    code="grounding_5_4_3_2_1",
    title="5-4-3-2-1 그라운딩",
    track=ActivityTrack.CALM_NOW,
    duration_sec=180,
    description="감각으로 '지금 여기'로 돌아오는 활동. 불안·공황·반추가 심할 때 도움돼요.",
    steps=[
        ActivityStep(10, "주변을 천천히 둘러보세요."),
        ActivityStep(40, "1) 보이는 것 5가지를 마음 속으로 말해봐요. (예: 책상, 시계, 창문…)"),
        ActivityStep(35, "2) 만질 수 있는 것 4가지. 손으로 가볍게 만져보면서요."),
        ActivityStep(30, "3) 들리는 소리 3가지. 멀리서 나는 소리도 좋아요."),
        ActivityStep(25, "4) 냄새 2가지. 못 찾으면 좋아하는 냄새 2가지를 떠올려요."),
        ActivityStep(20, "5) 맛 1가지. 입 안의 느낌이나 좋아하는 음식 맛이어도 좋아요."),
        ActivityStep(20, "지금 여기에 도착했어요. 호흡을 한 번 길게 해봐요."),
    ],
    tags=["grounding", "anxiety", "panic", "quick"],
)

BUTTERFLY_HUG = Activity(
    code="butterfly_hug",
    title="버터플라이 허그",
    track=ActivityTrack.CALM_NOW,
    duration_sec=120,
    description="양손을 가슴에 교차해 토닥이는 자기 진정 활동. EMDR에서 사용하는 방법이에요.",
    steps=[
        ActivityStep(10, "양손을 가슴 위에서 교차해 X자로 만들어요."),
        ActivityStep(90, "왼손, 오른손을 번갈아 가볍게 토닥여요. 1초에 한 번 정도 속도로요."),
        ActivityStep(20, "스스로에게 '괜찮아, 잘 하고 있어' 라고 마음 속으로 말해줘요."),
    ],
    tags=["self_soothing", "anxiety", "quick"],
)


# ── CBT 트랙 ────────────────────────────────────────────────────
THOUGHT_RECORD = Activity(
    code="cbt_thought_record",
    title="사고기록 (5단계)",
    track=ActivityTrack.CBT,
    duration_sec=900,
    description="자동으로 떠오른 생각을 점검하고 더 균형잡힌 시각을 찾는 CBT 핵심 기법.",
    steps=[
        ActivityStep(90, "1) 상황: 어떤 일이 있었나요? 간단히 적어주세요."),
        ActivityStep(120, "2) 자동 사고: 그때 머릿속에 떠오른 생각은? (예: '난 진짜 한심해')"),
        ActivityStep(60, "3) 감정과 강도(0–10): 어떤 감정이 어느 정도 들었나요?"),
        ActivityStep(240, "4) 증거 점검: 그 생각이 100% 사실이라는 증거는? 반대 증거는?"),
        ActivityStep(240, "5) 균형잡힌 사고: 친구가 같은 상황이라면 뭐라고 말해줄까요?"),
        ActivityStep(150, "감정 강도를 다시 0–10으로 평가해봐요. 변화가 있나요?"),
    ],
    tags=["cbt", "depression", "anxiety", "cognitive_restructuring"],
)

BEHAVIORAL_ACTIVATION = Activity(
    code="cbt_behavioral_activation",
    title="행동 활성화 — 작은 한 가지",
    track=ActivityTrack.CBT,
    duration_sec=300,
    description="무기력할 때 작은 행동 하나를 정해 실행. 행동이 기분을 바꿔요.",
    steps=[
        ActivityStep(60, "오늘·내일 할 수 있는 작은 일 1가지를 골라요. (예: 5분 산책, 좋아하는 노래 1곡, 친구에게 안부 메시지)"),
        ActivityStep(60, "예상 만족도(0–10)와 예상 성취감(0–10)을 적어주세요."),
        ActivityStep(60, "언제·어디서 할지 구체적으로 정해요."),
        ActivityStep(60, "실행 후 실제 만족도·성취감을 다시 적어요."),
        ActivityStep(60, "예측과 실제가 어떻게 달랐나요? 이 차이가 새로운 정보예요."),
    ],
    tags=["cbt", "depression", "behavioral_activation"],
)


# ── 마음챙김 (Mindfulness) ──────────────────────────────────────
MINDFUL_BREATH_10 = Activity(
    code="mindful_breath_10",
    title="10분 마음챙김 호흡",
    track=ActivityTrack.MINDFULNESS,
    duration_sec=600,
    description="호흡에 주의를 부드럽게 두는 정좌 명상. 매일 짧게 반복할수록 효과가 커져요.",
    steps=[
        ActivityStep(30, "편안한 자세로 앉으세요. 눈은 감거나 살짝 내리떠도 좋아요."),
        ActivityStep(60, "코로 들어오고 나가는 공기에 주의를 둬요. 어떤 느낌인지 관찰만 해요."),
        ActivityStep(450, "생각이 떠오르면 평가하지 않고, '아 생각이 났구나' 알아차린 다음 다시 호흡으로 돌아와요."),
        ActivityStep(60, "조금씩 주변 소리·몸의 감각으로 주의를 넓혀봐요."),
    ],
    tags=["mindfulness", "anxiety", "depression"],
)

BODY_SCAN = Activity(
    code="body_scan_8",
    title="바디스캔",
    track=ActivityTrack.MINDFULNESS,
    duration_sec=480,
    description="머리부터 발끝까지 천천히 주의를 옮기며 몸의 감각을 알아차리는 활동.",
    steps=[
        ActivityStep(30, "누워있거나 편안히 앉아주세요."),
        ActivityStep(60, "정수리부터 시작해요. 어떤 감각이 있는지 그냥 관찰해요."),
        ActivityStep(60, "이마, 눈, 턱… 얼굴 근육의 긴장을 알아차려요."),
        ActivityStep(60, "어깨, 팔, 손가락 끝까지 차례로 주의를 옮겨요."),
        ActivityStep(60, "가슴, 배의 호흡에 따른 움직임을 느껴봐요."),
        ActivityStep(60, "허리, 엉덩이, 허벅지까지 내려가요."),
        ActivityStep(60, "무릎, 종아리, 발목, 발가락 끝."),
        ActivityStep(90, "마지막으로 몸 전체를 하나로 느껴봐요. 천천히 깊은 호흡 3번."),
    ],
    tags=["mindfulness", "body_awareness", "sleep"],
)


# ── 친구관계 (PEERS 기반 — ref/02_feature_design.md §3) ──────────
PEER_CONFLICT_5STEP = Activity(
    code="peer_conflict_5steps",
    title="친구와의 갈등 — 5단계 가이드",
    track=ActivityTrack.PEER,
    duration_sec=600,
    description="다툼이 있을 때 충동적으로 반응하지 않고 단계적으로 풀어가는 방법.",
    steps=[
        ActivityStep(60, "1) 진정: 호흡 3번. 즉각 답장·반응 미루기."),
        ActivityStep(120, "2) 관점 듣기: 친구의 입장을 한 줄로 요약해봐요. 비난 없이."),
        ActivityStep(120, "3) 내 입장 표현: 비난 대신 '나' 메시지 (예: \"네가 ~ 했을 때 나는 ~ 느꼈어\")."),
        ActivityStep(120, "4) 타협 가능한 부분 찾기. 둘 다 만족하는 작은 합의 1가지."),
        ActivityStep(120, "5) 안 풀리면 잠시 거리두기도 OK. 시간이 필요할 수 있어요."),
        ActivityStep(60, "마무리: 시도해본 단계와 다음 시도를 적어두면 다음에 도움이 돼요."),
    ],
    tags=["peer", "conflict", "communication"],
)

PEER_INVITATION_PRACTICE = Activity(
    code="peer_invitation_practice",
    title="친구에게 먼저 제안하기 — 짧은 연습",
    track=ActivityTrack.PEER,
    duration_sec=300,
    description="새로운 친구를 사귀거나 관계를 유지하려면 *먼저* 작은 제안을 해보는 게 중요해요.",
    steps=[
        ActivityStep(60, "최근에 같이 시간 보내고 싶은 친구 1명을 떠올려봐요."),
        ActivityStep(60, "어떤 활동을 같이 할 수 있을지 2가지 선택지를 적어요. (예: 점심·자습)"),
        ActivityStep(60, "메시지 1줄로 가볍게 (예: \"이번 점심 같이 먹을래?\")."),
        ActivityStep(60, "거절당해도 괜찮아요. 거절은 그 활동이지 너 자체가 아니에요."),
        ActivityStep(60, "보낸 후 어떤 마음이었는지 기록해두면 다음 시도가 쉬워져요."),
    ],
    tags=["peer", "social_skills", "invitation"],
)


# ── 시험불안 4트랙 (ref/02_feature_design.md §4) ────────────────
TEST_ANXIETY_PLAN_2WEEKS = Activity(
    code="test_anxiety_plan_2weeks",
    title="시험 2주 전 — 계획과 인지 재구조화",
    track=ActivityTrack.TEST_ANXIETY,
    duration_sec=720,
    description="시험을 향한 2주 학습 계획 + '망하면 끝장이다' 같은 재앙화 사고 다루기.",
    steps=[
        ActivityStep(120, "남은 일정에 맞춰 과목별 작은 목표를 적어요. 완벽한 계획보다 *지속 가능한* 계획."),
        ActivityStep(120, "내가 시험에 대해 갖는 자동 사고를 1줄로 적어봐요. (예: \"못 보면 끝이다\")"),
        ActivityStep(180, "그 사고가 100% 사실이라는 증거 vs 반대 증거를 적어봐요."),
        ActivityStep(180, "친구가 같은 사고를 하고 있다면 뭐라고 말해줄까요? — 그 말을 자신에게도 해봐요."),
        ActivityStep(120, "매주 점검 — 계획대로 다 안 됐어도 80% 이상이면 충분해요."),
    ],
    tags=["test_anxiety", "cbt", "planning"],
)

TEST_ANXIETY_EVE_RITUAL = Activity(
    code="test_anxiety_eve_ritual",
    title="시험 24시간 전 — 안정 ritual",
    track=ActivityTrack.TEST_ANXIETY,
    duration_sec=420,
    description="시험 전날·당일 아침에 마음·몸을 안정시키는 짧은 루틴.",
    steps=[
        ActivityStep(60, "필요한 소지품 체크리스트를 미리 준비해요. (수험표·신분증·문구·시계)"),
        ActivityStep(60, "수면 최소 7시간. 새벽 공부는 보통 도움보다 해가 커요."),
        ActivityStep(60, "식사: 평소 먹던 음식. 새로운 음식·과한 카페인 피하기."),
        ActivityStep(60, "취침 전 호흡 4-7-8 (4초 들이마시고 7초 멈추고 8초 내쉬기) 5회."),
        ActivityStep(60, "아침: 가벼운 스트레칭 3분 + 따뜻한 물 한 컵."),
        ActivityStep(60, "스스로에게 자기진술: \"준비한 만큼 보여주면 충분해.\""),
        ActivityStep(60, "기록: 이 ritual을 마친 후 SUDS 0~10."),
    ],
    tags=["test_anxiety", "calm_now", "ritual"],
)

TEST_ANXIETY_DAY_GROUNDING = Activity(
    code="test_anxiety_day_grounding",
    title="시험 당일 — 5분 그라운딩",
    track=ActivityTrack.TEST_ANXIETY,
    duration_sec=300,
    description="시험 직전에 머리가 새하얘질 때 잠깐 마음을 가라앉히는 활동.",
    steps=[
        ActivityStep(30, "조용한 곳을 찾아 앉아요. 발이 바닥에 닿는 느낌에 집중."),
        ActivityStep(60, "4-7-8 호흡 5회. 천천히, 길게 내쉬기에 더 집중."),
        ActivityStep(60, "주변에서 보이는 것 5가지·들리는 소리 3가지를 마음 속으로 말해봐요."),
        ActivityStep(60, "자기진술: \"한 문제씩만 본다. 모르는 건 표시하고 넘긴다.\""),
        ActivityStep(60, "시험 시작 직전 어깨에 힘 빼고 한 번 더 깊은 숨."),
        ActivityStep(30, "마무리: 시험장에 들어가면 다른 학생 반응에 흔들리지 않기."),
    ],
    tags=["test_anxiety", "grounding", "quick"],
)

TEST_ANXIETY_POSTMORTEM = Activity(
    code="test_anxiety_postmortem",
    title="시험 후 — 자기 비판 다루기",
    track=ActivityTrack.TEST_ANXIETY,
    duration_sec=420,
    description="결과와 무관하게 자기 비판이 강하게 올라올 때 다루는 활동.",
    steps=[
        ActivityStep(60, "시험 직후 가장 강한 자동 사고 1줄: (예: \"또 망쳤어, 난 안 돼\")"),
        ActivityStep(60, "그 사고가 *지금 이 순간*에 도움이 되는지 점검해봐요. 안 된다면 잠시 옆에 두기."),
        ActivityStep(60, "이번 시험에서 *준비한 만큼은* 보여준 부분 1가지를 적어봐요."),
        ActivityStep(60, "다음에 다르게 해볼 1가지만 정해요. (전부 바꾸려 하지 말고)"),
        ActivityStep(60, "스스로에게: \"한 시험은 나의 전체가 아니야.\""),
        ActivityStep(60, "보상: 결과 무관하게 작은 휴식·산책·좋아하는 일 한 가지."),
        ActivityStep(60, "기록: SUDS 전후 비교."),
    ],
    tags=["test_anxiety", "cbt", "self_compassion"],
)


# ── 라이브러리 ──────────────────────────────────────────────────
LIBRARY: Dict[str, Activity] = {
    a.code: a for a in [
        BOX_BREATHING,
        GROUNDING_54321,
        BUTTERFLY_HUG,
        THOUGHT_RECORD,
        BEHAVIORAL_ACTIVATION,
        MINDFUL_BREATH_10,
        BODY_SCAN,
        # 친구관계
        PEER_CONFLICT_5STEP,
        PEER_INVITATION_PRACTICE,
        # 시험불안 4트랙
        TEST_ANXIETY_PLAN_2WEEKS,
        TEST_ANXIETY_EVE_RITUAL,
        TEST_ANXIETY_DAY_GROUNDING,
        TEST_ANXIETY_POSTMORTEM,
    ]
}


def list_all(track: Optional[ActivityTrack] = None, tag: Optional[str] = None) -> List[Activity]:
    items = list(LIBRARY.values())
    if track is not None:
        items = [a for a in items if a.track == track]
    if tag is not None:
        items = [a for a in items if tag in a.tags]
    return items


def get(code: str) -> Optional[Activity]:
    return LIBRARY.get(code)
