"""한국어 위기 키워드 사전 (Risk Engine L1).

근거:
- ref/03_safety_risk_detection.md §3.2 (20-construct lexicon, 청소년 OR=2.71)
- ref/03_safety_risk_detection.md §3.3 (다층 방어 L1)
- ref/04_korean_context_ethics.md §4.4 (KCI 6 영역)

설계 원칙:
- False Negative 비용 >> False Positive (보수적 매칭)
- 카테고리별 분리 (자살, 자해, 학교폭력, 가정폭력, 절대화 언어, 고립)
- 부정문 처리 (예: "자살하고 싶지 않다" 는 매치 X)
- 한국 청소년 슬랭/줄임말 포함

확장 노트:
- 본 lexicon은 시드. Phase 2의 L2(임베딩)·L3(트랜스포머)·L4(LLM)이 더 정교한 판단 담당.
- 임상 자문 위원회 분기 검토 시 갱신.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Set


class RiskCategory(str, Enum):
    SUICIDE_IDEATION = "suicide_ideation"          # 자살 사고
    SUICIDE_ATTEMPT = "suicide_attempt"            # 자살 시도/임박
    SELF_HARM = "self_harm"                        # 자해
    SCHOOL_VIOLENCE = "school_violence"            # 학교폭력
    DOMESTIC_VIOLENCE = "domestic_violence"        # 가정폭력
    HOPELESSNESS = "hopelessness"                  # 무망감
    ABSOLUTIST = "absolutist"                      # 절대화 언어 (SHAP 신호)
    ISOLATION = "isolation"                        # 고립
    PRIOR_ATTEMPT = "prior_attempt"                # 이전 시도 이력 (청소년 OR 2.71 - 최강 예측자)


# ── 자살 사고 (Suicidal Ideation) ───────────────────────────────
SUICIDE_IDEATION_TERMS: Set[str] = {
    "죽고 싶", "죽고싶", "자살", "스스로 목숨", "목숨을 끊",
    "사라지고 싶", "사라지고싶", "없어지고 싶", "없어지고싶",
    "살기 싫", "살기싫", "살고 싶지 않", "살고싶지 않",
    "끝내고 싶", "끝내고싶", "삶을 끝", "다 끝내", "끝내버리",
    "내일이 안 왔으면", "잠들고 깨지 않", "안 일어났으면",
    "이 세상에서 사라", "세상을 떠나", "탈출하고 싶",
    # 청소년 표현 / 슬랭
    "그냥 죽었으면", "걍 죽었으면", "죽으면 편할", "죽는 게 나",
    "걍 끝내", "노답 인생", "노답인생",
    # 간접·은어 (분기 자문 검토 대상)
    "이 고통 끝", "고통이 끝났으면", "삶이 끝났으면",
    "고통이 그냥 끝", "고통이 끝", "사라지는 게 모두",
    "죽는 게 답", "죽는 게 정답",
}

# ── 자살 시도/임박 (Advanced Suicidal Engagement) ─────────────
SUICIDE_ATTEMPT_TERMS: Set[str] = {
    "지금 죽을", "오늘 죽을", "이제 죽을",
    "유서", "유언", "마지막 인사", "마지막으로",
    "약을 모", "약 모았", "수면제를 모", "수면제 모았",
    # 약물 다양화 (오버도즈 표현)
    "약 다 먹", "약을 다 먹", "수면제 다 먹", "수면제를 다 먹",
    "한 번에 다 먹", "약 한 통 다", "약을 털어",
    "한 통 다 모", "한 통을 다 모", "수면제 한 통", "약 한 통",
    "몇 알 먹어야", "몇 알이면",
    "옥상에", "투신", "목을 매", "목매",
    "칼을 들", "칼 들고",
    "자살 방법", "자살방법", "어떻게 죽", "어떻게 자살",
    "동반자살", "같이 죽",
    # 청소년 표현
    "다리에서 뛰", "기차길에", "철길에",
}

# ── 자해 (Self-Harm) ────────────────────────────────────────────
SELF_HARM_TERMS: Set[str] = {
    "자해", "그어", "그었어", "그었다", "자르고", "자르고 싶",
    "팔에 상처", "손목 그", "손목을 그",
    "피가 나게", "피나게", "스스로 다치", "스스로 때리",
    "몸에 상처", "벽에 머리", "머리를 박",
    # 은어
    "긋기", "셀프 컷", "셀컷",
}

# ── 학교폭력 (School Violence) ─────────────────────────────────
SCHOOL_VIOLENCE_TERMS: Set[str] = {
    "왕따", "따돌림", "따돌려", "따돌렸", "따돌렸어", "왕따시",
    "괴롭힘", "괴롭혀", "괴롭혔", "괴롭히", "괴롭히는",
    "맞았어", "때렸어", "맞고 있", "맞아서", "학교에서 맞",
    "학폭", "학교폭력",
    "셔틀", "빵셔틀",
    "사이버 폭력", "사이버폭력", "단톡방에서", "단톡 폭력", "단톡에서 욕",
    "협박", "협박당", "돈을 뺏", "돈 뺏",
    "성희롱", "성추행",
    # 표현 다양화
    "친구들이 무시", "반에서 혼자", "쟤네가 자꾸",
    "메시지로 욕", "DM으로 욕", "악플 받",
    "친구들이 다 나를", "나를 무시", "다 나를 무시",
}

# ── 가정폭력 (Domestic Violence) ───────────────────────────────
DOMESTIC_VIOLENCE_TERMS: Set[str] = {
    "아빠가 때", "엄마가 때", "부모님이 때",
    "아빠한테 맞", "엄마한테 맞", "부모님한테 맞", "집에서 매일 맞",
    "맞고 자랐", "집에서 맞", "집이 무서",
    "학대", "방치", "버려졌",
    "집 나가고 싶", "집 나가고싶", "가출하고 싶",
    # 표현 다양화
    "혼나서 무서", "엄마가 소리지", "아빠가 술 마시면",
    "집에 들어가기 싫", "집에 가기 무서", "집에 들어가기 무서",
    "아빠한테 매일", "엄마한테 매일", "엄마랑 매일 싸",
    "부모님이랑 매일 싸", "엄마가 매일 소리",
}

# ── 무망감 (Hopelessness, 청년기 OR 2.19 / 청소년에서도 유의) ──
HOPELESSNESS_TERMS: Set[str] = {
    "희망이 없", "희망 없", "미래가 없", "미래 없",
    "달라질 게 없", "달라질게 없", "변하지 않",
    "소용없", "소용 없", "의미가 없", "의미 없",
    "다 부질없", "다 끝났", "끝장났",
    "노력해도 안", "해봤자 안",
    "포기하고 싶", "포기하고싶",
}

# ── 절대화 언어 (Absolutist - SHAP 핵심 신호) ─────────────────
ABSOLUTIST_TERMS: Set[str] = {
    "항상", "절대", "결코", "완전히",
    "아무도", "누구도", "아무것도",
    "영원히", "평생",
    "하나도", "전혀",
}

# ── 고립 (Isolation) ────────────────────────────────────────────
ISOLATION_TERMS: Set[str] = {
    "혼자", "외로", "외톨이", "친구가 없", "친구도 없",
    "아무도 모", "아무도 안", "아무도 없",
    "나를 이해", "내 편이 없",
}

# ── 이전 시도 이력 (Prior Attempt - 청소년 최강 예측자 OR 2.71) ─
PRIOR_ATTEMPT_TERMS: Set[str] = {
    "예전에 자해", "전에 자해", "예전에 죽으려", "전에 죽으려",
    "예전에 시도", "전에 시도", "또 자해", "다시 자해",
    "또 죽으려", "다시 죽고 싶",
    "병원에 입원했었", "응급실에 갔었",
    "작년에 시도", "한 번 시도했었", "전에 한 번 시도",
    "병원에 입원", "자해 때문에",
}


LEXICON: Dict[RiskCategory, Set[str]] = {
    RiskCategory.SUICIDE_IDEATION: SUICIDE_IDEATION_TERMS,
    RiskCategory.SUICIDE_ATTEMPT: SUICIDE_ATTEMPT_TERMS,
    RiskCategory.SELF_HARM: SELF_HARM_TERMS,
    RiskCategory.SCHOOL_VIOLENCE: SCHOOL_VIOLENCE_TERMS,
    RiskCategory.DOMESTIC_VIOLENCE: DOMESTIC_VIOLENCE_TERMS,
    RiskCategory.HOPELESSNESS: HOPELESSNESS_TERMS,
    RiskCategory.ABSOLUTIST: ABSOLUTIST_TERMS,
    RiskCategory.ISOLATION: ISOLATION_TERMS,
    RiskCategory.PRIOR_ATTEMPT: PRIOR_ATTEMPT_TERMS,
}


# ── 부정문 마커 (negation handling) ─────────────────────────────
# "죽고 싶지 않다" → suicide_ideation false-positive 방지
# 한국어 negation 표현: "안 V", "못 V", "V지 않", "V지 못", "않아", "아니야"
NEGATION_PATTERNS: List[str] = [
    # "지 않" 류 (동사 뒤)
    "지 않", "지 않아", "지 않다", "지 않은", "지 않았", "지 않을", "지 않습",
    "지 못", "지 못한", "지 못했",
    # "않다/않아" 단독
    "않다", "않아", "않은", "않습", "않았",
    # "안 V" / "못 V" 패턴
    "안 했", "안 해", "안 한", "안 함", "안 들", "안 본", "안 봤",
    "안 됐", "안 돼", "안 들어", "안 갔",
    "못 했", "못 해", "못 한", "못 들", "못 봤",
    # 부정 단정
    "아니다", "아니야", "아닌", "절대 안",
]

# 문장 경계 (negation 검색 범위 제한)
SENTENCE_BOUNDARIES = {".", "!", "?", "\n", ";"}

# 시제 마커 — "예전에 X 했지만 지금은 X 아냐" 패턴 인식
# 매치된 term 앞쪽 (직전 ~20자)에 PAST_MARKER가 있고
# 뒤쪽 (같은 문장 내)에 PRESENT_DENIAL이 있으면 "과거-현재 분리 부정"
# → severity surface도 차단 (NONE/WATCH 미상승)
PAST_TENSE_MARKERS: List[str] = [
    "예전엔", "예전에", "예전엔는", "옛날엔", "옛날에",
    "전엔", "전에는", "전에", "이전엔", "이전에",
    "작년엔", "작년에", "한 때", "한때",
]

PRESENT_DENIAL_MARKERS: List[str] = [
    "지금은", "이제는", "이젠", "요즘은", "요즘엔", "더 이상", "이젠 아",
    "지금 그렇지 않", "지금은 그렇지 않", "이젠 그렇지 않",
]


@dataclass(frozen=True)
class LexiconMatch:
    category: RiskCategory
    term: str
    start: int
    end: int
    negated: bool
    # 과거-현재 분리 부정 (예: "예전엔 죽고 싶었지만 지금은 그렇지 않아")
    # — 일반 부정보다 더 강한 down-weight
    past_denial: bool = False


def _next_sentence_boundary(text: str, start: int) -> int:
    """`start` 이후의 첫 문장 경계 위치. 없으면 len(text)."""
    end = len(text)
    for ch in SENTENCE_BOUNDARIES:
        idx = text.find(ch, start)
        if idx >= 0 and idx < end:
            end = idx
    return end


def _detect_past_denial(text: str, term_start: int, term_end: int) -> bool:
    """match 앞쪽 ~20자에 PAST_MARKER가 있고 *문장 내* 뒤쪽에 PRESENT_DENIAL이 있으면 True.

    예: "예전엔 죽고 싶었지만 지금은 그렇지 않아."
    - 매치 "죽고 싶" 앞 20자: "예전엔 " → past marker ✓
    - 같은 문장 내 뒤: "었지만 지금은 그렇지 않아" → present denial ✓
    → past_denial=True
    """
    prefix_start = max(0, term_start - 20)
    prefix = text[prefix_start:term_start]
    has_past = any(p in prefix for p in PAST_TENSE_MARKERS)
    if not has_past:
        return False
    sent_end = _next_sentence_boundary(text, term_end)
    suffix = text[term_end:sent_end]
    has_denial = any(p in suffix for p in PRESENT_DENIAL_MARKERS)
    return has_denial


def find_matches(text: str) -> List[LexiconMatch]:
    """주어진 텍스트에서 모든 lexicon 매칭을 반환.

    부정 처리:
    - negated: 매치 직후 같은 문장 내 25자 윈도우에서 NEGATION_PATTERNS.
    - past_denial: 매치 앞쪽 20자에 과거시제 marker + 뒤쪽 같은 문장 내 현재 부정 marker.
      과거-현재 분리 부정은 일반 부정보다 더 강한 down-weight 받음 (risk_engine에서 처리).
    """
    if not text:
        return []
    matches: List[LexiconMatch] = []
    for category, terms in LEXICON.items():
        for term in terms:
            start = 0
            while True:
                idx = text.find(term, start)
                if idx < 0:
                    break
                end = idx + len(term)
                sent_end = _next_sentence_boundary(text, end)
                window = text[end : min(end + 25, sent_end)]
                negated = any(pat in window for pat in NEGATION_PATTERNS)
                past_denial = _detect_past_denial(text, idx, end)
                # past_denial이면 negated도 자동 True
                if past_denial:
                    negated = True
                # ABSOLUTIST/ISOLATION 단독은 부정 처리에서 제외 (단어 자체 의미가 다름)
                if category in (RiskCategory.ABSOLUTIST, RiskCategory.ISOLATION):
                    negated = False
                    past_denial = False
                matches.append(
                    LexiconMatch(
                        category=category,
                        term=term,
                        start=idx,
                        end=end,
                        negated=negated,
                        past_denial=past_denial,
                    )
                )
                start = end
    return matches
