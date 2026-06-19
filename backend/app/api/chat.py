"""Chat API — POST /chat/messages, GET 히스토리/대화 목록."""

from typing import List, Optional

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import ACCESS_TOKEN_COOKIE, csrf_guard
from app.api.scope import resolve_student_id
from app.db import get_db
from app.services.chat_service import (
    list_conversations,
    list_messages,
    send_message,
)
from app.services.llm.base import LLMProvider
from app.services.llm.factory import get_provider

router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(csrf_guard)])


def get_llm() -> LLMProvider:
    """FastAPI 의존성 — 테스트에서 override 가능."""
    return get_provider()


class SendMessageRequest(BaseModel):
    student_id_hashed: str = Field(..., min_length=1, max_length=128)
    content: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[int] = None


class MessageOut(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: str
    risk_level: Optional[str]
    was_canned_crisis: bool
    llm_provider: Optional[str]
    llm_model: Optional[str]


class ConversationOut(BaseModel):
    id: int
    student_id_hashed: str
    started_at: str
    last_message_at: str
    closed_at: Optional[str]


class SendMessageResponse(BaseModel):
    conversation_id: int
    assistant: MessageOut
    user_message_id: int
    risk: dict
    decision: Optional[dict] = None
    notifications: List[dict] = []
    was_canned_crisis: bool
    script_id: Optional[str]


def _msg_out(m) -> MessageOut:
    return MessageOut(
        id=m.id,
        conversation_id=m.conversation_id,
        role=m.role,
        content=m.content,
        created_at=m.created_at.isoformat(),
        risk_level=m.risk_level,
        was_canned_crisis=m.was_canned_crisis,
        llm_provider=m.llm_provider,
        llm_model=m.llm_model,
    )


@router.post("/messages", response_model=SendMessageResponse)
def send(
    req: SendMessageRequest,
    authorization: Optional[str] = Header(default=None),
    cookie_token: Optional[str] = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE),
    db: Session = Depends(get_db),
    llm: LLMProvider = Depends(get_llm),
) -> SendMessageResponse:
    sid = resolve_student_id(
        body_student_id=req.student_id_hashed,
        authorization=authorization,
        cookie_token=cookie_token,
        db=db,
    )
    try:
        result = send_message(
            db,
            student_id_hashed=sid,
            content=req.content,
            conversation_id=req.conversation_id,
            llm=llm,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # fetch the assistant message
    msgs = list_messages(db, conversation_id=result.conversation_id)
    asst = next(m for m in msgs if m.id == result.assistant_message_id)

    return SendMessageResponse(
        conversation_id=result.conversation_id,
        assistant=_msg_out(asst),
        user_message_id=result.user_message_id,
        risk=result.risk.to_dict(),
        decision=result.decision.to_dict() if result.decision is not None else None,
        notifications=result.notifications,
        was_canned_crisis=result.was_canned_crisis,
        script_id=result.script_id,
    )


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageOut])
def conv_messages(conversation_id: int, db: Session = Depends(get_db)) -> List[MessageOut]:
    return [_msg_out(m) for m in list_messages(db, conversation_id=conversation_id)]


@router.get("/conversations", response_model=List[ConversationOut])
def student_conversations(
    student_id_hashed: str = Query(..., min_length=1, max_length=128),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> List[ConversationOut]:
    rows = list_conversations(db, student_id_hashed=student_id_hashed, limit=limit)
    return [
        ConversationOut(
            id=c.id,
            student_id_hashed=c.student_id_hashed,
            started_at=c.started_at.isoformat(),
            last_message_at=c.last_message_at.isoformat(),
            closed_at=c.closed_at.isoformat() if c.closed_at else None,
        )
        for c in rows
    ]
