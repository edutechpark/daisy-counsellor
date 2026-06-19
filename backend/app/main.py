"""FastAPI 엔트리포인트 — Phase 0 안전 인프라."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import activities as activities_api
from app.api import admin as admin_api
from app.api import audit as audit_api
from app.api import auth as auth_api
from app.api import chat as chat_api
from app.api import checkin as checkin_api
from app.api import consent as consent_api
from app.api import escalation as escalation_api
from app.api import health as health_api
from app.api import metrics as metrics_api
from app.api import resources as resources_api
from app.api import risk as risk_api
from app.api import summary as summary_api
from app.config import APP_NAME, APP_VERSION, CORS_ORIGINS
from app.db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    import os

    init_db()
    # 테스트·CI에선 스케줄러 시작 금지 (COUNSELLOR_DISABLE_SCHEDULER=1)
    if os.environ.get("COUNSELLOR_DISABLE_SCHEDULER") != "1":
        try:
            from app.scheduler import start_scheduler
            start_scheduler()
        except Exception:
            pass
    yield
    try:
        from app.scheduler import stop_scheduler
        stop_scheduler()
    except Exception:
        pass


app = FastAPI(
    title=f"{APP_NAME} backend",
    version=APP_VERSION,
    description="AI 정서지원 상담교사 — 안전 인프라 (Risk Engine L1+L2, Escalation, Audit, Consent, RAG, Summary)",
    lifespan=lifespan,
)

# CORS — env COUNSELLOR_CORS_ORIGINS 에 프론트 도메인 등록 (cookie 인증 위해 credentials)
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-CSRF-Token"],
    )

app.include_router(health_api.router)
app.include_router(auth_api.router)
app.include_router(risk_api.router)
app.include_router(escalation_api.router)
app.include_router(checkin_api.router)
app.include_router(chat_api.router)
app.include_router(activities_api.router)
app.include_router(resources_api.router)
app.include_router(consent_api.router)
app.include_router(audit_api.router)
app.include_router(admin_api.router)
app.include_router(summary_api.router)
app.include_router(metrics_api.router)
