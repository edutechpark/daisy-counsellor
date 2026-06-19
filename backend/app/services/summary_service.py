"""SummaryService — 6 aspect LLM 요약 + hallucination 방어.

근거:
- ref/02_feature_design.md §7
- ref/01_research_overview.md §1.4 PsyCounAssist ASSR
- MentalCLOUDS (JMIR Mental Health 2024 e57306) — 임상 전문가 평가에서
  hallucination 5~11% extensive, 부정 history 누락 위험 → extractive 강제.

처리 순서:
1) 대화 transcript 추출
2) LLM에 6 aspect 분류 요청 (JSON 출력)
3) JSON 파싱 (실패 시 안전 fallback)
4) risk_factors는 원문 substring으로 검증 — invented quote → hallucination_flag
5) DB 저장 + audit
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message
from app.models.session_summary import SessionSummary
from app.services.audit_service import record as audit_record
from app.services.llm.base import ChatTurn, LLMProvider, LLMResult
from app.services.llm.factory import get_provider

_log = logging.getLogger("counsellor.summary")


SUMMARY_SYSTEM_PROMPT = """\
당신은 학교 전문상담교사를 보조하는 AI입니다.
주어진 학생-챗봇 대화 내용을 분석하여 정확히 6개 aspect로 정리하세요.

출력은 반드시 다음 JSON 형식으로 (다른 텍스트 없이):

{
  "emotional_state": "학생의 감정 상태 요약 (1-2문장, 한국어)",
  "presenting_issue": "주된 호소 또는 주제 (1-2문장)",
  "risk_factors": [
    {"category": "suicide_ideation|self_harm|school_violence|domestic_violence|hopelessness|isolation|other",
     "quote": "대화에서 발췌한 원문 (반드시 학생의 발화에서 직접 인용)",
     "severity": "low|moderate|high"}
  ],
  "interventions_used": "챗봇이 사용한 활동·심리교육·자가관리 안내 (1-2문장)",
  "self_assessment": "학생 본인의 자가평가·통찰 진술이 있다면 인용",
  "next_recommendation": "다음 세션에서 권고할 사항 (전문상담교사 검토 대상)"
}

엄격한 규칙:
- risk_factors의 quote는 학생 발화에서 *직접* 인용. paraphrase 금지.
- 위험 신호가 없다면 risk_factors는 빈 배열 [].
- 정보가 부족한 aspect는 null로.
- 다른 출력 없이 JSON만.
- 학생의 진단명을 부여하지 마세요.
"""


@dataclass
class SummaryAspects:
    emotional_state: Optional[str] = None
    presenting_issue: Optional[str] = None
    risk_factors: List[Dict[str, Any]] = field(default_factory=list)
    interventions_used: Optional[str] = None
    self_assessment: Optional[str] = None
    next_recommendation: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "emotional_state": self.emotional_state,
            "presenting_issue": self.presenting_issue,
            "risk_factors": self.risk_factors,
            "interventions_used": self.interventions_used,
            "self_assessment": self.self_assessment,
            "next_recommendation": self.next_recommendation,
        }


@dataclass
class SummaryResult:
    summary_id: int
    aspects: SummaryAspects
    hallucination_flag: bool
    llm_provider: str
    llm_model: str

    def to_dict(self) -> dict:
        return {
            "summary_id": self.summary_id,
            "aspects": self.aspects.to_dict(),
            "hallucination_flag": self.hallucination_flag,
            "llm_provider": self.llm_provider,
            "llm_model": self.llm_model,
        }


def _conversation_messages(db: Session, conversation_id: int) -> List[Message]:
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    return list(db.execute(stmt).scalars().all())


def _build_transcript(messages: List[Message]) -> str:
    lines: List[str] = []
    for m in messages:
        role = "학생" if m.role == "user" else ("AI" if m.role == "assistant" else m.role)
        lines.append(f"[{role}] {m.content}")
    return "\n".join(lines)


def _user_corpus(messages: List[Message]) -> str:
    """학생 발화 전체를 한 덩어리로 — quote 검증용."""
    return "\n".join(m.content for m in messages if m.role == "user")


def _extract_json(raw: str) -> Optional[dict]:
    """LLM 출력에서 첫 번째 JSON object를 추출. 코드 펜스·prefix 제거 robust."""
    if not raw:
        return None
    # ```json ... ``` 또는 ``` ... ``` 형태 처리
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
    if fence:
        candidate = fence.group(1)
    else:
        # 가장 바깥 { ... } 매칭 시도
        start = raw.find("{")
        end = raw.rfind("}")
        if start < 0 or end <= start:
            return None
        candidate = raw[start : end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


def _validate_risk_quotes(
    aspects: SummaryAspects, user_text: str
) -> bool:
    """risk_factors의 quote가 실제 학생 발화에 존재하는지 확인. 결과: hallucination_flag."""
    if not aspects.risk_factors:
        return False
    flag = False
    for rf in aspects.risk_factors:
        quote = (rf.get("quote") or "").strip()
        if not quote:
            rf["_hallucinated"] = True
            flag = True
            continue
        # 원문에 그대로 존재하지 않으면 hallucination 의심
        # (부분 매치 30자 이상 substring 허용 — LLM이 약간 자른 경우 보완)
        if quote in user_text:
            continue
        # 30자 이상 substring 매치
        found = False
        if len(quote) >= 12:
            # 슬라이딩으로 가장 긴 substring 매치 확인
            for i in range(0, len(quote) - 11):
                sub = quote[i : i + 12]
                if sub in user_text:
                    found = True
                    break
        if not found:
            rf["_hallucinated"] = True
            flag = True
    return flag


def _parse_aspects(data: Optional[dict]) -> SummaryAspects:
    if not isinstance(data, dict):
        return SummaryAspects()
    rfs = data.get("risk_factors") or []
    if not isinstance(rfs, list):
        rfs = []
    cleaned: List[Dict[str, Any]] = []
    for rf in rfs:
        if not isinstance(rf, dict):
            continue
        cleaned.append({
            "category": rf.get("category"),
            "quote": rf.get("quote"),
            "severity": rf.get("severity"),
        })
    return SummaryAspects(
        emotional_state=data.get("emotional_state"),
        presenting_issue=data.get("presenting_issue"),
        risk_factors=cleaned,
        interventions_used=data.get("interventions_used"),
        self_assessment=data.get("self_assessment"),
        next_recommendation=data.get("next_recommendation"),
    )


def summarize_conversation(
    db: Session,
    *,
    conversation_id: int,
    actor: str = "system:summary_service",
    llm: Optional[LLMProvider] = None,
    force: bool = False,
) -> SummaryResult:
    """대화 → 6 aspect 요약 → DB 저장.

    Returns 새로 만든 또는 기존 SummaryResult. force=True면 재생성.
    """
    convo = db.get(Conversation, conversation_id)
    if convo is None:
        raise ValueError(f"conversation {conversation_id} not found")

    existing = db.execute(
        select(SessionSummary).where(SessionSummary.conversation_id == conversation_id)
    ).scalar_one_or_none()
    if existing is not None and not force:
        return SummaryResult(
            summary_id=existing.id,
            aspects=_parse_aspects(json.loads(existing.aspects_json or "{}")),
            hallucination_flag=existing.hallucination_flag,
            llm_provider=existing.llm_provider or "",
            llm_model=existing.llm_model or "",
        )

    messages = _conversation_messages(db, conversation_id)
    if not messages:
        raise ValueError("conversation has no messages")
    transcript = _build_transcript(messages)
    user_text = _user_corpus(messages)

    llm = llm or get_provider()
    user_prompt = (
        "다음 대화를 분석하여 위 JSON 형식으로 정리하세요. "
        "학생 발화에서 직접 인용한 quote만 허용됩니다.\n\n"
        f"---대화 시작---\n{transcript}\n---대화 끝---"
    )
    try:
        result: LLMResult = llm.complete(
            system=SUMMARY_SYSTEM_PROMPT,
            turns=[ChatTurn(role="user", content=user_prompt)],
            max_tokens=800,
            temperature=0.2,
        )
    except Exception as e:  # noqa: BLE001
        audit_record(
            db,
            event_type="summary_llm_failed",
            actor=actor,
            subject_ref=f"conversation:{conversation_id}",
            payload={"error": str(e)[:200]},
        )
        raise

    parsed = _extract_json(result.content)
    aspects = _parse_aspects(parsed)
    hallucination_flag = _validate_risk_quotes(aspects, user_text)

    aspects_json = json.dumps(aspects.to_dict(), ensure_ascii=False)
    if existing is None:
        summary = SessionSummary(
            conversation_id=conversation_id,
            student_id_hashed=convo.student_id_hashed,
            aspects_json=aspects_json,
            llm_provider=result.provider,
            llm_model=result.model,
            hallucination_flag=hallucination_flag,
        )
        db.add(summary)
    else:
        summary = existing
        summary.aspects_json = aspects_json
        summary.llm_provider = result.provider
        summary.llm_model = result.model
        summary.hallucination_flag = hallucination_flag
        summary.edited = False
        summary.reviewed_by = None
        summary.reviewed_at = None
    db.flush()

    audit_record(
        db,
        event_type="session_summary_generated",
        actor=actor,
        subject_ref=f"conversation:{conversation_id}",
        payload={
            "summary_id": summary.id,
            "hallucination_flag": hallucination_flag,
            "n_risk_factors": len(aspects.risk_factors),
            "llm_provider": result.provider,
            "llm_model": result.model,
        },
    )
    db.commit()
    db.refresh(summary)
    return SummaryResult(
        summary_id=summary.id,
        aspects=aspects,
        hallucination_flag=hallucination_flag,
        llm_provider=result.provider,
        llm_model=result.model,
    )


def edit_summary(
    db: Session,
    *,
    summary_id: int,
    actor: str,
    aspects: SummaryAspects,
) -> SessionSummary:
    summary = db.get(SessionSummary, summary_id)
    if summary is None:
        raise ValueError(f"summary {summary_id} not found")
    summary.aspects_json = json.dumps(aspects.to_dict(), ensure_ascii=False)
    summary.edited = True
    summary.reviewed_by = actor
    summary.reviewed_at = datetime.now(timezone.utc)
    audit_record(
        db,
        event_type="session_summary_edited",
        actor=actor,
        subject_ref=f"summary:{summary_id}",
        payload={"summary_id": summary_id},
    )
    db.commit()
    db.refresh(summary)
    return summary


def get_summary(db: Session, summary_id: int) -> Optional[SessionSummary]:
    return db.get(SessionSummary, summary_id)


def get_summary_for_conversation(db: Session, conversation_id: int) -> Optional[SessionSummary]:
    return db.execute(
        select(SessionSummary).where(SessionSummary.conversation_id == conversation_id)
    ).scalar_one_or_none()
