"""APScheduler — 백그라운드 잡 (가명화).

Phase 2: 분리된 worker (Celery/RQ)로 이동 권고.
"""

import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.db import SessionLocal
from app.services.anonymization_service import run_all
from app.services.audit_service import record as audit_record

_log = logging.getLogger("counsellor.scheduler")
_scheduler: BackgroundScheduler = None  # type: ignore


def _anonymization_job() -> None:
    db = SessionLocal()
    try:
        result = run_all(db)
        audit_record(
            db,
            event_type="anonymization_run",
            actor="system:scheduler",
            payload=result,
        )
        _log.info("anonymization_run: %s", result)
    except Exception as e:  # pragma: no cover
        _log.exception("anonymization job failed: %s", e)
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone="UTC")
    # 매일 02:00 UTC (KST 11:00) — 학생 활동 시간대 회피
    _scheduler.add_job(_anonymization_job, "cron", hour=2, minute=0, id="anonymize_daily")
    _scheduler.start()
    _log.info("scheduler started")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
