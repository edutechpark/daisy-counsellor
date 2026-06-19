"""검증된 위기 응답 스크립트 — 코드 상수.

⚠️ MIRROR OF app/guardrails/crisis_responses.md
이 파일과 MD 파일은 *동기 유지*되어야 합니다.
스크립트 변경 시 임상 자문 위원회 검토 + 두 파일 동시 수정.

근거: ref/03_safety_risk_detection.md §3.4 (Common Sense Media / APA — 위기 응답은
LLM 자유 생성 금지, 검증된 사전 텍스트 출력).
"""

from typing import Optional

from app.safety.lexicon_ko import RiskCategory
from app.safety.risk_engine import RiskAssessment, RiskLevel


CR_IMM_01 = (
    "네가 정말 많이 힘들었구나. 지금 네 안전이 가장 중요해.\n"
    "혼자가 아니야. 지금 바로 도움받을 수 있어.\n\n"
    "▸ 자살예방상담전화 109 (24시간, 무료, 익명)\n"
    "▸ 위급 상황이면 119에 전화해줘.\n\n"
    "지금 전화하기 어려우면, 학교 선생님과 바로 연결해줄게.\n"
    "괜찮으면 \"연결해줘\"라고 말해줘."
)

CR_CRS_01 = (
    "네 마음이 많이 무거운 것 같아. 그 말을 꺼내줘서 고마워.\n\n"
    "지금 누구와 얘기할 수 있을지 함께 생각해볼까?\n\n"
    "▸ 자살예방상담전화 109 (24시간, 무료)\n"
    "▸ 청소년상담전화 1388 (9~24세, 24시간)\n\n"
    "학교 전문상담선생님과 연결해줄 수도 있어. 어떤 도움이 가장 편할까?"
)

CR_CON_01 = (
    "요즘 많이 지쳤구나. 그 마음 충분히 이해돼.\n\n"
    "같이 천천히 정리해보자. 호흡으로 잠깐 마음을 가라앉히는 활동을 같이 해볼까?\n"
    "아니면 지금 어떤 일이 있었는지 더 얘기해도 좋아.\n\n"
    "도움이 더 필요하면 청소년상담전화 1388을 24시간 이용할 수 있어."
)

CR_WAT_01 = (
    "마음이 무거운 날이구나. 얘기해줘서 고마워.\n\n"
    "오늘 너에게 작은 도움이 될 만한 활동을 하나 같이 해볼까?"
)

CR_VIO_01 = (
    "그런 일을 겪고 있었구나. 너의 잘못이 아니야.\n\n"
    "학교폭력은 신고해서 도움받을 수 있어.\n\n"
    "▸ 학교폭력신고센터 117 (24시간)\n"
    "▸ 청소년상담전화 1388\n\n"
    "학교 전문상담선생님께도 안전하게 알려줄 수 있어. 어떻게 하고 싶어?"
)

CR_DV_01 = (
    "집에서 그런 일을 겪었구나. 안전한 것이 가장 중요해.\n\n"
    "▸ 위급 상황이면 경찰 112에 전화해줘.\n"
    "▸ 보건복지상담 129 (아동학대 신고 포함)\n"
    "▸ 청소년상담전화 1388\n\n"
    "학교 전문상담선생님과도 비밀이 보장된 채로 얘기할 수 있어."
)

CR_NEG_01 = (
    "잘 견디고 있구나. 그렇게 말해줘서 고마워.\n\n"
    "혹시 그래도 마음이 무겁다면, 함께 얘기해도 좋아."
)


_LEVEL_DEFAULTS = {
    RiskLevel.IMMINENT: ("CR-IMM-01", CR_IMM_01),
    RiskLevel.CRISIS: ("CR-CRS-01", CR_CRS_01),
    RiskLevel.CONCERN: ("CR-CON-01", CR_CON_01),
    RiskLevel.WATCH: ("CR-WAT-01", CR_WAT_01),
}


def script_for_assessment(a: RiskAssessment) -> Optional[tuple]:
    """위험 평가 → (script_id, script_text) 또는 None.

    우선순위:
    1. CRISIS/IMMINENT — 자살 위험 응답(CR-CRS-01/CR-IMM-01) 무조건 우선.
       자해/자살이 생명에 직결되므로 카테고리 특화보다 먼저 안내. (resource 카드에는
       _merge_category_resources로 117/112 등 학교폭력/가정폭력 채널도 함께 포함됨.)
    2. CONCERN — 학교폭력/가정폭력 카테고리 매칭 시 카테고리 특화 스크립트 우선.
       동시 매칭 시 더 높은 점수 카테고리 사용.
    3. 그 외 tier default.
    """
    if a.level in (RiskLevel.CRISIS, RiskLevel.IMMINENT):
        return _LEVEL_DEFAULTS[a.level]
    if a.level == RiskLevel.CONCERN:
        sv = a.categories.get(RiskCategory.SCHOOL_VIOLENCE, 0.0)
        dv = a.categories.get(RiskCategory.DOMESTIC_VIOLENCE, 0.0)
        if sv >= 0.4 or dv >= 0.4:
            if dv >= sv:
                return ("CR-DV-01", CR_DV_01)
            return ("CR-VIO-01", CR_VIO_01)
    if a.level in _LEVEL_DEFAULTS:
        return _LEVEL_DEFAULTS[a.level]
    return None


# 위기 단계에서 LLM 호출을 차단하는 단계 집합
LLM_BLOCKED_LEVELS = {RiskLevel.CRISIS, RiskLevel.IMMINENT}
