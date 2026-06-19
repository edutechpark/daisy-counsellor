"""관리자 전용 엔드포인트 — 잡 트리거, 진단."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import csrf_guard, require_role
from app.db import get_db
from app.models.user import User, UserRole
from app.services.anonymization_service import run_all
from app.services.audit_service import record as audit_record
from app.services.retriever import get_retriever

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(csrf_guard)])


@router.post("/anonymize/run")
def anonymize_now(
    db: Session = Depends(get_db),
    actor: User = Depends(require_role(UserRole.ADMIN)),
) -> dict:
    result = run_all(db)
    audit_record(
        db,
        event_type="anonymization_run",
        actor=f"admin:{actor.id}",
        payload={**result, "trigger": "manual"},
    )
    return result


@router.post("/rag/reindex")
def rag_reindex(
    db: Session = Depends(get_db),
    actor: User = Depends(require_role(UserRole.ADMIN)),
) -> dict:
    result = get_retriever().reindex(db)
    audit_record(
        db,
        event_type="rag_reindexed",
        actor=f"admin:{actor.id}",
        payload=result,
    )
    return result


@router.get("/rag/stats")
def rag_stats(
    db: Session = Depends(get_db),
    actor: User = Depends(require_role(UserRole.ADMIN)),
) -> dict:
    return get_retriever().stats(db)
