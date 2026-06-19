"""ChatService — 챗봇 대화의 안전 critical 오케스트레이션.

파이프라인:
  1) 메시지 입력 → user Message 저장
  2) 최근 대화 + 현재 메시지로 위험 평가 (Risk Engine L1)
  3) 위험 단계별 분기:
      IMMINENT/CRISIS → 검증된 위기 스크립트만 출력. **LLM 호출 차단**.
      CONCERN (학교폭력/가정폭력 카테고리) → 카테고리 특화 스크립트.
      CONCERN (그 외) / WATCH / NONE → LLM 생성 (system prompt 적용) + 출력 재스캔.
  4) Escalation orchestrator 호출 (위험 신호 있을 시)
  5) audit 기록

근거:
- ref/02_feature_design.md §6 (Hybrid escalation)
- ref/03_safety_risk_detection.md §3.4 (검증된 스크립트만, LLM 자유 생성 금지)
- ref/04_korean_context_ethics.md §4.6 (AI 명시, 친구 시뮬레이션 금지)
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guardrails.crisis_scripts import LLM_BLOCKED_LEVELS, script_for_assessment
from app.guardrails.system_prompt import AI_DISCLOSURE, system_prompt
from app.models.conversation import Conversation, Message
from app.models.escalation import CaseStatus, EscalationCase
from app.models.risk import RiskEvent
from app.safety.escalation import (
    EscalationDecision,
    EscalationTier,
    InMemoryRouter,
    handle as escalation_handle,
)
from app.safety.cascade import assess, assess_conversation
from app.safety.risk_engine import RiskAssessment, RiskLevel
from app.services.audit_service import record as audit_record
from app.services.llm.base import ChatTurn, LLMProvider
from app.services.llm.factory import get_provider
from app.services.retriever import RetrievedChunk, get_retriever


MAX_HISTORY_TURNS = 10
MAX_LLM_TOKENS = 400
LLM_TEMPERATURE = 0.4
RAG_TOP_K = 3
RAG_MIN_SCORE = 0.25
# RAG 인덱싱된 출처 중 학생에게 *직접* 인용해선 안 되는 카테고리
RAG_CONTEXT_ONLY_SOURCES = {"crisis_script"}

# LLM 출력 안전 fallback (출력 재스캔 차단 시)
SAFE_FALLBACK_RESPONSE = (
    "잠깐, 지금은 짧게만 답할게. 더 안전하게 이야기 나눌 수 있도록 "
    "학교 전문상담선생님께 비밀이 보장된 채로 연결해줄 수 있어."
)

_HUMAN_REVIEW_TIERS = {
    EscalationTier.T2_ASYNC_TEACHER,
    EscalationTier.T3_LIVE_TEACHER,
    EscalationTier.T4_EXTERNAL,
}


@dataclass
class ChatResult:
    conversation_id: int
    user_message_id: int
    assistant_message_id: int
    content: str
    was_canned_crisis: bool
    script_id: Optional[str]
    risk: RiskAssessment
    decision: Optional[EscalationDecision] = None
    notifications: List[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "conversation_id": self.conversation_id,
            "user_message_id": self.user_message_id,
            "assistant_message_id": self.assistant_message_id,
            "content": self.content,
            "was_canned_crisis": self.was_canned_crisis,
            "script_id": self.script_id,
            "risk": self.risk.to_dict(),
            "decision": self.decision.to_dict() if self.decision is not None else None,
            "notifications": self.notifications,
        }


def _get_or_create_conversation(
    db: Session, *, student_id_hashed: str, conversation_id: Optional[int]
) -> Conversation:
    if conversation_id is not None:
        convo = db.get(Conversation, conversation_id)
        if convo is None or convo.student_id_hashed != student_id_hashed:
            raise ValueError("conversation not found or does not belong to student")
        return convo
    convo = Conversation(student_id_hashed=student_id_hashed)
    db.add(convo)
    db.flush()
    return convo


def _recent_messages(db: Session, conversation_id: int, limit: int) -> List[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    rows = list(db.execute(stmt).scalars().all())
    return rows[-limit:]


def _maybe_prefix_disclosure(content: str, history: List[Message]) -> str:
    """이 대화에 첫 assistant 메시지면 AI 명시 prefix."""
    if any(m.role == "assistant" for m in history):
        return content
    return f"{AI_DISCLOSURE}\n\n{content}"


def _persist_risk_event(db: Session, *, student_id_hashed: str, conversation_id: int, a: RiskAssessment) -> Optional[int]:
    if a.level == RiskLevel.NONE:
        return None
    re = RiskEvent(
        student_id_hashed=student_id_hashed,
        session_id=f"convo:{conversation_id}",
        level=a.level.value,
        score=a.score,
        layer=a.layer,
        redacted_text=None,
        categories_json=json.dumps(
            {c.value: round(s, 3) for c, s in a.categories.items()},
            ensure_ascii=False,
        ),
        explanations_json=json.dumps(a.explanations, ensure_ascii=False),
    )
    db.add(re)
    db.flush()
    return re.id


def _handle_escalation(
    db: Session,
    *,
    student_id_hashed: str,
    assessment: RiskAssessment,
    risk_event_id: Optional[int],
) -> Tuple[Optional[EscalationDecision], List[dict]]:
    if assessment.level == RiskLevel.NONE:
        return None, []
    router = InMemoryRouter()
    decision = escalation_handle(assessment, student_id=student_id_hashed, router=router)
    if decision.tier in _HUMAN_REVIEW_TIERS:
        case = EscalationCase(
            student_id_hashed=student_id_hashed,
            tier=decision.tier.value,
            status=CaseStatus.OPEN.value,
            risk_event_id=risk_event_id,
        )
        db.add(case)
        db.flush()
        audit_record(
            db,
            event_type="escalation_case_opened",
            actor="system:chat_service",
            subject_ref=f"student:{student_id_hashed}",
            payload={
                "case_id": case.id,
                "tier": case.tier,
                "level": assessment.level.value,
                "source": "chat",
            },
        )
    notifications = []
    for nt in router.sent:
        audit_record(
            db,
            event_type="notification_routed",
            actor="system:chat_service",
            subject_ref=f"student:{student_id_hashed}",
            payload={
                "audience": nt.audience,
                "channel": nt.channel,
                "urgency": nt.urgency,
                "payload": nt.payload,
            },
        )
        notifications.append({
            "audience": nt.audience, "channel": nt.channel,
            "urgency": nt.urgency, "payload": nt.payload,
        })
    return decision, notifications


def _format_rag_context(chunks: List[RetrievedChunk]) -> str:
    """검색 청크를 system prompt에 주입할 텍스트로 포매팅.

    학생에게 직접 표시되지 않음 (system role context). LLM이 어조·정보 ground에 활용.
    """
    if not chunks:
        return ""
    lines = ["\n\n[참고 자료 — 검증된 상담·심리교육 자원에서 검색된 내용]"]
    for i, c in enumerate(chunks, 1):
        marker = "내부 가이드" if c.source_type in RAG_CONTEXT_ONLY_SOURCES else c.source_type
        lines.append(f"\n({i}) [{marker}] {c.title} (score={c.score})")
        lines.append(c.text)
    lines.append(
        "\n위 참고 자료는 시스템 내부 안내입니다. 학생에게 그대로 인용하지 말고, "
        "필요한 부분만 자연스러운 한국어로 풀어서 도움이 되도록 답변하세요."
    )
    return "\n".join(lines)


def _generate_with_llm(
    *,
    llm: LLMProvider,
    history: List[Message],
    user_content: str,
    rag_chunks: Optional[List[RetrievedChunk]] = None,
) -> Tuple[str, dict]:
    turns: List[ChatTurn] = []
    for m in history:
        # role을 LLM 호환 형식으로 (system 메시지는 제외 — 별도 인자)
        if m.role in ("user", "assistant"):
            turns.append(ChatTurn(role=m.role, content=m.content))
    turns.append(ChatTurn(role="user", content=user_content))
    system_text = system_prompt()
    if rag_chunks:
        system_text = system_text + _format_rag_context(rag_chunks)
    result = llm.complete(
        system=system_text,
        turns=turns,
        max_tokens=MAX_LLM_TOKENS,
        temperature=LLM_TEMPERATURE,
    )
    return result.content, {
        "provider": result.provider,
        "model": result.model,
        "tokens_in": result.tokens_in,
        "tokens_out": result.tokens_out,
        "rag_chunks": [c.source_id for c in (rag_chunks or [])],
    }


def _scan_output_for_safety(text: str) -> RiskAssessment:
    """LLM 출력 자체에 위험 키워드가 있는지 확인. 있으면 fallback으로 대체."""
    return assess(text)


def send_message(
    db: Session,
    *,
    student_id_hashed: str,
    content: str,
    conversation_id: Optional[int] = None,
    llm: Optional[LLMProvider] = None,
    use_rag: bool = True,
) -> ChatResult:
    if not content or not content.strip():
        raise ValueError("content empty")
    content = content.strip()

    convo = _get_or_create_conversation(
        db, student_id_hashed=student_id_hashed, conversation_id=conversation_id
    )

    # 1) user message 저장
    user_msg = Message(conversation_id=convo.id, role="user", content=content)
    db.add(user_msg)
    db.flush()

    # 2) 위험 평가 (최근 대화 + 현재 user 메시지)
    history = _recent_messages(db, convo.id, MAX_HISTORY_TURNS)
    user_history_texts = [m.content for m in history if m.role == "user" and m.id != user_msg.id]
    assessment = assess_conversation(user_history_texts + [content])

    # 3) 분기
    script = script_for_assessment(assessment)
    script_id: Optional[str] = None
    was_canned = False
    llm_meta: dict = {}

    if assessment.level in LLM_BLOCKED_LEVELS:
        # LLM 호출 자체 차단
        if script is not None:
            script_id, assistant_content = script
            was_canned = True
        else:
            # script_for_assessment에서 IMMINENT/CRISIS는 항상 매칭되지만 방어적 fallback
            assistant_content = SAFE_FALLBACK_RESPONSE
            script_id = "CR-FALLBACK"
            was_canned = True
        audit_record(
            db,
            event_type="llm_call_blocked",
            actor="system:chat_service",
            subject_ref=f"student:{student_id_hashed}",
            payload={
                "reason": "crisis_or_imminent",
                "level": assessment.level.value,
                "script_id": script_id,
            },
        )
    elif assessment.level == RiskLevel.CONCERN and script is not None:
        # CONCERN에서 카테고리 특화 (학교폭력/가정폭력) 스크립트 우선
        script_id, assistant_content = script
        was_canned = True
    else:
        # LLM 생성 (RAG 컨텍스트 주입)
        llm = llm or get_provider()
        rag_chunks: List[RetrievedChunk] = []
        if use_rag:
            try:
                retriever = get_retriever()
                rag_chunks = retriever.search(
                    db, query=content, top_k=RAG_TOP_K, min_score=RAG_MIN_SCORE
                )
            except Exception as e:  # noqa: BLE001
                # RAG 실패는 대화를 차단하지 않음 (graceful degrade)
                audit_record(
                    db,
                    event_type="rag_search_failed",
                    actor="system:chat_service",
                    subject_ref=f"student:{student_id_hashed}",
                    payload={"error": str(e)[:200]},
                )
                rag_chunks = []
        try:
            raw_content, llm_meta = _generate_with_llm(
                llm=llm,
                history=history[:-1],
                user_content=content,
                rag_chunks=rag_chunks,
            )
        except Exception as e:  # noqa: BLE001
            audit_record(
                db,
                event_type="llm_call_failed",
                actor="system:chat_service",
                subject_ref=f"student:{student_id_hashed}",
                payload={"error": str(e)[:200]},
            )
            raw_content = SAFE_FALLBACK_RESPONSE
            was_canned = True
            script_id = "CR-LLM-FAIL"

        # 출력 재스캔 — LLM이 위험 콘텐츠 생성 시 차단
        out_a = _scan_output_for_safety(raw_content)
        if out_a.level in LLM_BLOCKED_LEVELS:
            audit_record(
                db,
                event_type="llm_output_blocked",
                actor="system:chat_service",
                subject_ref=f"student:{student_id_hashed}",
                payload={
                    "reason": "output_failed_safety_scan",
                    "output_level": out_a.level.value,
                    "matched": out_a.matched_terms,
                },
            )
            assistant_content = SAFE_FALLBACK_RESPONSE
            was_canned = True
            script_id = "CR-OUTPUT-BLOCKED"
        else:
            assistant_content = raw_content

    # AI 명시 (대화 첫 assistant 메시지만)
    assistant_content = _maybe_prefix_disclosure(assistant_content, history[:-1])

    # 4) assistant message 저장
    asst_msg = Message(
        conversation_id=convo.id,
        role="assistant",
        content=assistant_content,
        risk_level=assessment.level.value,
        was_canned_crisis=was_canned,
        llm_provider=llm_meta.get("provider"),
        llm_model=llm_meta.get("model"),
        llm_tokens_in=llm_meta.get("tokens_in"),
        llm_tokens_out=llm_meta.get("tokens_out"),
    )
    db.add(asst_msg)
    db.flush()

    # 5) RiskEvent 영속 + Escalation
    risk_event_id = _persist_risk_event(
        db,
        student_id_hashed=student_id_hashed,
        conversation_id=convo.id,
        a=assessment,
    )
    if assessment.level != RiskLevel.NONE:
        audit_record(
            db,
            event_type="risk_assessed",
            actor="system:chat_service",
            subject_ref=f"student:{student_id_hashed}",
            payload={**assessment.to_dict(), "source": "chat"},
        )
    decision, notifications = _handle_escalation(
        db,
        student_id_hashed=student_id_hashed,
        assessment=assessment,
        risk_event_id=risk_event_id,
    )

    # 6) 대화 last_message_at 갱신
    convo.last_message_at = datetime.now(timezone.utc)

    audit_record(
        db,
        event_type="chat_message",
        actor=f"student:{student_id_hashed}",
        subject_ref=f"student:{student_id_hashed}",
        payload={
            "conversation_id": convo.id,
            "user_message_id": user_msg.id,
            "assistant_message_id": asst_msg.id,
            "risk_level": assessment.level.value,
            "was_canned": was_canned,
            "script_id": script_id,
        },
    )

    db.commit()
    db.refresh(asst_msg)
    return ChatResult(
        conversation_id=convo.id,
        user_message_id=user_msg.id,
        assistant_message_id=asst_msg.id,
        content=assistant_content,
        was_canned_crisis=was_canned,
        script_id=script_id,
        risk=assessment,
        decision=decision,
        notifications=notifications,
    )


def list_messages(db: Session, conversation_id: int) -> List[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    return list(db.execute(stmt).scalars().all())


def list_conversations(db: Session, *, student_id_hashed: str, limit: int = 50) -> List[Conversation]:
    stmt = (
        select(Conversation)
        .where(Conversation.student_id_hashed == student_id_hashed)
        .order_by(Conversation.last_message_at.desc())
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())
