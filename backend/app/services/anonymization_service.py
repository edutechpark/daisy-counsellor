"""가명화 서비스 — 24시간 경과 데이터 자동 가명화.

근거:
- ref/04_korean_context_ethics.md §4.6 (24h 자동 가명화, 보호자 동의 시 보존)
- ref/05_architecture_recommendations.md §5.6 (데이터 최소화)

정책:
- CheckIn.free_text: 24h 후 원문 삭제, "[REDACTED-{tags}]" 토큰으로 대체.
  derived_tags(자살/자해/학교폭력 등 카테고리)는 보존 — 모니터링·분석용.
- RiskEvent.redacted_text: 위험 신호 segment는 보존 (임상 검토에 필수).
  단, 이미 가명화된 텍스트만 저장된 상태.
- 위험 등급별 보존 기간 (정책):
    NONE / WATCH      → free_text 24h, 메타 90d
    CONCERN / CRISIS  → free_text 24h, 메타 1y (임상 검토)
    IMMINENT          → free_text 24h, 메타 영구 (의무 기록)

추후 Phase 2: 보호자 동의 시 보존 기간 연장 (consent.scope=DATA_RETENTION).
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.checkin import CheckIn


ANONYMIZE_AFTER_HOURS = 24


def _placeholder(tags: list) -> str:
    if not tags:
        return "[REDACTED]"
    return f"[REDACTED:{','.join(sorted(tags))}]"


def anonymize_checkin_free_text(
    db: Session,
    *,
    older_than_hours: int = ANONYMIZE_AFTER_HOURS,
    commit: bool = True,
) -> int:
    """24h 경과한 CheckIn.free_text를 가명화.

    Returns: 가명화 처리한 row 개수.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=older_than_hours)
    stmt = (
        select(CheckIn)
        .where(CheckIn.timestamp < cutoff)
        .where(CheckIn.anonymized_at.is_(None))
        .where(CheckIn.free_text.is_not(None))
    )
    rows = list(db.execute(stmt).scalars().all())
    now = datetime.now(timezone.utc)
    count = 0
    for ci in rows:
        try:
            import json
            tags = json.loads(ci.derived_tags_json or "[]")
        except Exception:
            tags = []
        ci.free_text = _placeholder(tags)
        ci.anonymized_at = now
        count += 1
    if commit:
        db.commit()
    return count


def run_all(db: Session) -> dict:
    """모든 가명화 작업 실행. 스케줄러 또는 admin 트리거에서 호출."""
    checkin_count = anonymize_checkin_free_text(db)
    return {
        "checkins_anonymized": checkin_count,
        "executed_at": datetime.now(timezone.utc).isoformat(),
    }
