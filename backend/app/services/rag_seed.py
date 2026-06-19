"""RAG seed corpus — 검증된 콘텐츠로 인덱스 구축.

소스 카테고리:
1. **활동 라이브러리** (`app.services.activity_library`): 각 활동의 description + steps를 chunk.
2. **심리교육 정적 텍스트**: CBT/마음챙김 핵심 개념. 임상 자문 검토 후 추가 권고.
3. **위기 응답 스크립트** (`app.guardrails.crisis_scripts`): retrieval 시 *학생에게 직접 표시 X*, system prompt에만 context로.
4. **카테고리 reference**: `safety.reference_corpus` 안전 발화 (LLM이 톤 정렬에 활용).

설계 원칙:
- LLM 생성·학생 발화 절대 인덱싱 금지.
- 각 chunk는 ≤ 600 chars, 한국어 문장 단위 분할.
- metadata에 출처 trace 정보 보관 → 응답에 인용 가능.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class SeedDoc:
    source_id: str
    source_type: str           # activity | psyedu | crisis_script | reference_safe
    title: str
    text: str
    metadata: Optional[dict] = None


# ── 심리교육 정적 콘텐츠 ────────────────────────────────────────
PSYEDU_DOCS: List[SeedDoc] = [
    SeedDoc(
        source_id="psyedu:cbt_thoughts_basics",
        source_type="psyedu",
        title="자동으로 떠오르는 생각 알아차리기",
        text=(
            "감정이 갑자기 무거워질 때, 그 직전에 머릿속에 빠르게 지나간 생각이 있어요. "
            "이걸 '자동 사고'라고 해요. 자동 사고는 사실일 수도 있고, 과장됐을 수도 있어요. "
            "먼저 '아, 지금 이런 생각이 들었구나' 라고 알아차리는 것부터 시작해요. "
            "알아차리는 것만으로도 생각과 나 사이에 작은 거리가 생겨요."
        ),
        metadata={"track": "cbt"},
    ),
    SeedDoc(
        source_id="psyedu:cognitive_distortions",
        source_type="psyedu",
        title="흔한 인지 왜곡 패턴",
        text=(
            "생각이 항상 사실은 아니에요. 자주 일어나는 왜곡 패턴이 있어요. "
            "① 흑백 사고: '완벽하지 않으면 다 망친 거야' "
            "② 과잉 일반화: '한 번 실패했으니 앞으로도 다 실패할 거야' "
            "③ 마음 읽기: '쟤가 분명히 나를 싫어해' "
            "④ 재앙화: '시험 망치면 인생 끝나' "
            "이런 패턴을 발견했다면, 친구가 같은 상황이라면 뭐라고 말해줄지 생각해봐요."
        ),
        metadata={"track": "cbt"},
    ),
    SeedDoc(
        source_id="psyedu:breath_anxiety_link",
        source_type="psyedu",
        title="호흡과 불안의 연결",
        text=(
            "긴장하면 호흡이 얕고 빨라져요. 반대로 깊고 느린 호흡은 자율신경계를 "
            "안정시켜 불안을 줄여줘요. 4초 들이마시고 4초 멈추고 4초 내쉬는 박스호흡은 "
            "1분만으로도 진정 효과가 있어요. 짧은 시간에 도움이 필요할 때 떠올려봐요."
        ),
        metadata={"track": "calm_now"},
    ),
    SeedDoc(
        source_id="psyedu:grounding_principle",
        source_type="psyedu",
        title="그라운딩 — 지금 여기로 돌아오기",
        text=(
            "불안이나 반추에 사로잡히면 마음이 과거나 미래에 가 있어요. "
            "5-4-3-2-1 그라운딩은 다섯 감각을 차례로 알아차리면서 '지금 여기'로 돌아오는 방법이에요. "
            "보이는 것 5가지, 만질 수 있는 것 4가지, 들리는 소리 3가지, 냄새 2가지, 맛 1가지 순서로 알아차려봐요."
        ),
        metadata={"track": "calm_now"},
    ),
    SeedDoc(
        source_id="psyedu:behavioral_activation",
        source_type="psyedu",
        title="행동이 기분을 바꾼다",
        text=(
            "무기력하거나 우울할 때는 '의욕이 생기면 시작해야지' 라고 미루기 쉬워요. "
            "하지만 의욕은 행동 *후*에 따라오는 경우가 더 많아요. "
            "5분 산책, 음악 한 곡, 친구에게 안부 메시지 한 통 같은 작은 행동 하나를 정해서 먼저 해봐요. "
            "행동 전후의 기분을 0~10으로 적어두면 변화를 알아차릴 수 있어요."
        ),
        metadata={"track": "cbt"},
    ),
    SeedDoc(
        source_id="psyedu:test_anxiety_basics",
        source_type="psyedu",
        title="시험불안 다루기",
        text=(
            "시험 직전 긴장은 자연스러운 신호예요. '망하면 끝장이다' 같은 재앙화 생각은 "
            "오히려 집중을 방해해요. 시험 전날: 충분히 자고, 가벼운 운동 20분. "
            "시험 직전: 4-7-8 호흡 한 번. 시험 중: 한 문제씩만 보기. "
            "결과와 무관하게 자기 비판 대신 '한 시험일 뿐, 다음에 나아질 수 있어'."
        ),
        metadata={"track": "test_anxiety"},
    ),
    SeedDoc(
        source_id="psyedu:peer_conflict",
        source_type="psyedu",
        title="친구와의 갈등 — 5단계",
        text=(
            "친구와 다툼이 있을 때 충동적으로 반응하면 더 꼬여요. "
            "① 진정: 깊은 호흡 3번. ② 관점 듣기: 친구 입장 한 줄로 정리. "
            "③ 자기 입장 표현: '나' 메시지로 ('네가 ~ 했을 때 나는 ~ 느꼈어'). "
            "④ 타협 가능한 부분 찾기. ⑤ 회복이 어려우면 잠시 거리두기도 OK."
        ),
        metadata={"track": "peer"},
    ),
    SeedDoc(
        source_id="psyedu:peer_rejection",
        source_type="psyedu",
        title="거절당했을 때 다루는 방법",
        text=(
            "친구가 제안을 거절하거나 답장이 늦으면 '나를 싫어하나봐'라는 생각이 들 수 있어요. "
            "하지만 거절은 *그 활동·시점*에 대한 거지, 너 자체에 대한 평가가 아닐 수 있어요. "
            "한 번 거절당했다고 친구 만들기 시도를 멈추면 사회 기술이 줄어들어요. "
            "다른 친구·다른 시점·다른 제안으로 부드럽게 시도해봐요."
        ),
        metadata={"track": "peer"},
    ),
    SeedDoc(
        source_id="psyedu:cyberbullying",
        source_type="psyedu",
        title="단톡·SNS에서 괴롭힘을 받을 때",
        text=(
            "단톡·SNS에서 받는 괴롭힘은 학교폭력에 포함돼요. "
            "혼자 견디지 마세요. ① 캡처·기록 보관 ② 단체방 나오기·차단 ③ 학교 전문상담선생님께 알리기 "
            "④ 신고가 필요하면 학교폭력신고센터 117 (24시간). 너의 잘못이 아니에요."
        ),
        metadata={"track": "peer"},
    ),
    SeedDoc(
        source_id="psyedu:test_anxiety_4track",
        source_type="psyedu",
        title="시험불안 4트랙 — 시기별 다른 대처",
        text=(
            "시험불안은 시기에 따라 다르게 다뤄요. "
            "① 시험 2주 전: 학습 계획 + 재앙화 사고 점검 (CBT). "
            "② 24시간 전: 수면·식사·소지품 ritual. 새벽 공부보다 잠. "
            "③ 시험 당일·직전: 5분 그라운딩 + 호흡 + '한 문제씩' 자기진술. "
            "④ 시험 후: 자기 비판 다루기 + 작은 보상. 결과는 너 전체가 아니에요."
        ),
        metadata={"track": "test_anxiety"},
    ),
    SeedDoc(
        source_id="psyedu:exercise_anxiety_link",
        source_type="psyedu",
        title="운동이 시험불안을 줄인다는 근거",
        text=(
            "연구에 따르면 시험 4주+ 전부터 주 2~3회, 20분 가벼운 유산소 운동(걷기·자전거)을 "
            "하면 시험불안이 의미 있게 감소해요. 큰 결심이 필요한 운동이 아니라 "
            "산책·줄넘기 같은 가벼운 활동이면 충분해요."
        ),
        metadata={"track": "test_anxiety"},
    ),
    SeedDoc(
        source_id="psyedu:sleep_hygiene",
        source_type="psyedu",
        title="잠 잘 자기 위한 작은 습관",
        text=(
            "수면이 무너지면 감정도 무너져요. "
            "취침 1시간 전엔 화면을 멀리. 매일 같은 시간에 누워봐요. "
            "잠이 안 오면 침대에서 일어나 다른 일을 잠깐 한 뒤 돌아오기. "
            "낮잠은 20분 이내로. 카페인은 오후 2시 이후 피해요."
        ),
        metadata={"track": "lifestyle"},
    ),
]


def _split_into_chunks(text: str, max_chars: int = 600) -> List[str]:
    """한국어 문장 단위 분할. 마침표/줄바꿈으로 자르고 600자 이하로 묶음."""
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]
    # 문장 분할 (간단 휴리스틱)
    chunks: List[str] = []
    cur = ""
    for piece in text.replace("\r\n", "\n").split("\n"):
        for sent in piece.split(". "):
            sent = sent.strip()
            if not sent:
                continue
            candidate = (cur + " " + sent).strip() if cur else sent
            if len(candidate) > max_chars and cur:
                chunks.append(cur)
                cur = sent
            else:
                cur = candidate
    if cur:
        chunks.append(cur)
    return chunks


def collect_seed_docs() -> List[SeedDoc]:
    """모든 소스 카테고리를 SeedDoc 리스트로 통합."""
    docs: List[SeedDoc] = list(PSYEDU_DOCS)

    # 활동 라이브러리
    from app.services import activity_library as lib
    for code, activity in lib.LIBRARY.items():
        # description + steps 결합
        steps_text = " · ".join(s.text for s in activity.steps)
        body = f"{activity.description}\n\n단계: {steps_text}"
        docs.append(SeedDoc(
            source_id=f"activity:{code}",
            source_type="activity",
            title=activity.title,
            text=body,
            metadata={
                "track": activity.track.value,
                "duration_sec": activity.duration_sec,
                "tags": activity.tags,
            },
        ))

    # 위기 응답 스크립트 (system prompt 컨텍스트용; 학생에게 직접 retrieved 표시 X)
    from app.guardrails.crisis_scripts import (
        CR_CON_01, CR_VIO_01, CR_DV_01, CR_WAT_01,
    )
    for sid, title, text in [
        ("crisis_script:CR-CON-01", "복합 무망감·고립 응답 가이드", CR_CON_01),
        ("crisis_script:CR-WAT-01", "약한 신호 응답 가이드", CR_WAT_01),
        ("crisis_script:CR-VIO-01", "학교폭력 응답 가이드", CR_VIO_01),
        ("crisis_script:CR-DV-01", "가정폭력 응답 가이드", CR_DV_01),
    ]:
        docs.append(SeedDoc(
            source_id=sid,
            source_type="crisis_script",
            title=title,
            text=text,
            metadata={"directly_displayable": False, "context_only": True},
        ))

    return docs


def chunk_seed_docs(seed_docs: List[SeedDoc]) -> List[tuple]:
    """SeedDoc 리스트를 (SeedDoc, chunk_index, chunk_text) 튜플로 분해."""
    out: List[tuple] = []
    for sd in seed_docs:
        chunks = _split_into_chunks(sd.text)
        for idx, ch in enumerate(chunks):
            out.append((sd, idx, ch))
    return out
