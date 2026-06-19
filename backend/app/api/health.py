from fastapi import APIRouter

from app.config import APP_NAME, APP_VERSION

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION}
