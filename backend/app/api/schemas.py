"""API Pydantic 스키마."""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class RiskScanRequest(BaseModel):
    text: Optional[str] = Field(default=None, description="평가할 단일 메시지")
    messages: Optional[List[str]] = Field(default=None, description="최근 대화 메시지들 (시간순)")
    student_id: Optional[str] = Field(default=None, description="해시된 학생 식별자 (선택)")
    session_id: Optional[str] = Field(default=None, description="세션 식별자 (선택)")


class RiskScanResponse(BaseModel):
    level: str
    score: float
    categories: Dict[str, float]
    matched_terms: List[str]
    explanations: List[str]
    layer: str


class EscalationHandleRequest(BaseModel):
    text: Optional[str] = None
    messages: Optional[List[str]] = None
    student_id: str = Field(..., description="해시된 학생 식별자")
    session_id: Optional[str] = None


class EscalationHandleResponse(BaseModel):
    risk: RiskScanResponse
    decision: dict
    notifications: List[dict]


class ConsentGrantRequest(BaseModel):
    student_id_hashed: str
    scope: str
    granted_by: str = Field(..., description="student | guardian:<hashed> | teacher:<id>")
    notes: Optional[str] = None
    expires_at: Optional[str] = None  # ISO datetime


class ConsentRecord(BaseModel):
    id: int
    student_id_hashed: str
    scope: str
    status: str
    granted_by: Optional[str]
    granted_at: Optional[str]
    revoked_at: Optional[str]
    expires_at: Optional[str]


class AuditEventOut(BaseModel):
    id: int
    timestamp: str
    event_type: str
    actor: str
    subject_ref: Optional[str]
    payload_json: str


# ── CheckIn ────────────────────────────────────────────────────
class CheckInSubmitRequest(BaseModel):
    student_id_hashed: str = Field(..., min_length=1, max_length=128)
    happiness: int = Field(..., ge=0, le=10)
    sadness: int = Field(..., ge=0, le=10)
    anger: int = Field(..., ge=0, le=10)
    stress: int = Field(..., ge=0, le=10)
    worry: int = Field(..., ge=0, le=10)
    academic_anxiety: int = Field(..., ge=0, le=10)
    free_text: Optional[str] = Field(default=None, max_length=500)

    @field_validator("free_text")
    @classmethod
    def _strip(cls, v):
        if v is None:
            return None
        v = v.strip()
        return v or None


class CheckInOut(BaseModel):
    id: int
    student_id_hashed: str
    timestamp: str
    happiness: int
    sadness: int
    anger: int
    stress: int
    worry: int
    academic_anxiety: int
    free_text: Optional[str]
    derived_tags: List[str]
    risk_event_id: Optional[int]


class CheckInSubmitResponse(BaseModel):
    checkin: CheckInOut
    risk: Optional[RiskScanResponse] = None
    decision: Optional[dict] = None
    notifications: List[dict] = Field(default_factory=list)


class CheckInSummaryResponse(BaseModel):
    days: int
    count: int
    averages: Dict[str, float] = Field(default_factory=dict)
    max: Dict[str, int] = Field(default_factory=dict)
    chronic_stress: bool = False
    latest_at: Optional[str] = None
