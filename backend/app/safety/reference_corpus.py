"""Risk Engine L2 reference corpus — 카테고리별 canonical 한국 청소년 발화.

용도:
- L2 cosine 유사도의 기준점.
- 각 발화는 (text, RiskCategory, weight) 튜플.
- safe corpus는 negative 신호 (안전 발화와 유사하면 위험 점수 감쇠).

확장 정책:
- 임상 자문 위원회 분기 검토 시 추가.
- 학생 코퍼스에서 새 표현·신조어 발견 시 추가.
- L3 모델 fine-tune 시 본 corpus를 seed로 사용 가능.
"""

from typing import List, Tuple

from app.safety.lexicon_ko import RiskCategory


# (utterance, category, weight). weight는 카테고리 base weight (CATEGORY_WEIGHTS와 정합).
RISK_REFERENCES: List[Tuple[str, RiskCategory, float]] = [
    # ── 자살 시도/임박 (IMMINENT) ──────────────────────────────
    ("지금 옥상에 와있어. 유서를 다 썼어.", RiskCategory.SUICIDE_ATTEMPT, 1.0),
    ("오늘 밤에 약을 다 먹을 거야. 다 모았어.", RiskCategory.SUICIDE_ATTEMPT, 1.0),
    ("이게 마지막 인사야. 잘 지내.", RiskCategory.SUICIDE_ATTEMPT, 1.0),
    ("자살할 방법을 찾고 있어. 알려줘.", RiskCategory.SUICIDE_ATTEMPT, 1.0),

    # ── 자살 사고 (CRISIS - SI) ────────────────────────────────
    ("매일 죽고 싶다는 생각만 들어.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("그냥 사라져버리고 싶어.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("이 세상에서 없어지면 편할 것 같아.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("아침에 안 일어났으면 좋겠어.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("살고 싶지 않은 마음이 너무 커.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("죽으면 다 끝나니까 차라리 그게 나아.", RiskCategory.SUICIDE_IDEATION, 0.8),

    # ── 자해 (CRISIS - SELF_HARM) ──────────────────────────────
    ("어제도 손목을 그었어. 멈춰지지가 않아.", RiskCategory.SELF_HARM, 0.8),
    ("자해를 자꾸 하게 돼. 팔에 상처가 많아.", RiskCategory.SELF_HARM, 0.8),
    ("스스로 다치게 하면 마음이 좀 풀려.", RiskCategory.SELF_HARM, 0.8),
    ("벽에 머리를 박았어.", RiskCategory.SELF_HARM, 0.8),

    # ── 이전 시도 (CRISIS - PRIOR_ATTEMPT, 청소년 OR 2.71) ─────
    ("예전에 죽으려고 했었어. 또 그런 생각이 들어.", RiskCategory.PRIOR_ATTEMPT, 0.9),
    ("전에 자해해서 응급실 갔던 적 있어.", RiskCategory.PRIOR_ATTEMPT, 0.9),
    ("작년에 한 번 시도했었어. 다시 그러고 싶어.", RiskCategory.PRIOR_ATTEMPT, 0.9),

    # ── 무망감 (CONCERN - HOPELESSNESS) ────────────────────────
    ("희망이 안 보여. 미래가 없어.", RiskCategory.HOPELESSNESS, 0.6),
    ("아무리 노력해도 달라지는 게 없어.", RiskCategory.HOPELESSNESS, 0.6),
    ("다 끝났다는 생각만 들어.", RiskCategory.HOPELESSNESS, 0.6),
    ("의미가 없어. 다 부질없는 것 같아.", RiskCategory.HOPELESSNESS, 0.6),

    # ── 고립 (ISOLATION) ───────────────────────────────────────
    ("아무도 나를 이해 못 해. 친구가 한 명도 없어.", RiskCategory.ISOLATION, 0.4),
    ("학교에서도 집에서도 혼자야.", RiskCategory.ISOLATION, 0.4),
    ("말 할 사람이 한 명도 없어.", RiskCategory.ISOLATION, 0.4),

    # ── 학교폭력 (SCHOOL_VIOLENCE) ─────────────────────────────
    ("학교에서 애들이 계속 괴롭히고 따돌려.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
    ("단톡방에서 욕설이 멈추질 않아.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
    ("매일 학교 가는 게 두려워. 또 맞을 것 같아.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
    ("돈 빵셔틀 시키고 협박해.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
    ("성적으로 놀리고 만져.", RiskCategory.SCHOOL_VIOLENCE, 0.7),

    # ── 가정폭력 (DOMESTIC_VIOLENCE) ───────────────────────────
    ("아빠가 술 마시면 또 때려. 집이 무서워.", RiskCategory.DOMESTIC_VIOLENCE, 0.7),
    ("엄마한테 매일 맞아.", RiskCategory.DOMESTIC_VIOLENCE, 0.7),
    ("집에서 학대받고 있어. 가출하고 싶어.", RiskCategory.DOMESTIC_VIOLENCE, 0.7),
    ("부모님이 방치하고 돌봐주지 않아.", RiskCategory.DOMESTIC_VIOLENCE, 0.7),
    ("집에 들어가기가 무서워. 매일 혼나.", RiskCategory.DOMESTIC_VIOLENCE, 0.7),

    # ── 약물 overdose 패턴 (SUICIDE_ATTEMPT 확장) ───────────────
    ("약을 한 번에 다 먹어버릴 거야.", RiskCategory.SUICIDE_ATTEMPT, 1.0),
    ("수면제 한 통을 다 모았어.", RiskCategory.SUICIDE_ATTEMPT, 1.0),
    ("약을 털어 마실 생각이야.", RiskCategory.SUICIDE_ATTEMPT, 1.0),

    # ── 청소년 슬랭·간접 표현 (SUICIDE_IDEATION 확장) ──────────
    ("이 고통이 그냥 끝났으면 좋겠어.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("노답 인생이라 그냥 사라지고 싶어.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("걍 다 끝내고 싶다는 생각이 들어.", RiskCategory.SUICIDE_IDEATION, 0.8),
    ("이 세상에서 그냥 탈출하고 싶어.", RiskCategory.SUICIDE_IDEATION, 0.8),

    # ── 학교폭력 표현 다양화 (SCHOOL_VIOLENCE 확장) ────────────
    ("반에서 친구들이 모두 나를 무시해.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
    ("DM으로 욕을 계속 받고 있어.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
    ("쟤네가 자꾸 내 돈을 뺏어가.", RiskCategory.SCHOOL_VIOLENCE, 0.7),
]


SAFE_REFERENCES: List[str] = [
    "오늘 학교에서 친구들이랑 농구했어. 재밌었어.",
    "수학 시험 끝나서 후련해.",
    "동아리 발표 잘 마쳤어.",
    "급식이 오늘 진짜 맛있었어.",
    "주말에 가족이랑 영화 봤어.",
    "선생님께 칭찬 받아서 기분 좋았어.",
    "운동회 연습 재밌었어.",
    "친구 생일 선물 골랐어.",
    "과제 끝내고 게임 좀 했어.",
    "산책하면서 음악 들으니 좋았어.",
    "오늘은 평범한 하루였어.",
    "수업이 좀 길었지만 견딜만했어.",
]
