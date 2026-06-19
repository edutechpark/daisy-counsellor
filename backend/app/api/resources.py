from typing import List, Optional

from fastapi import APIRouter, Query

from app.safety.resources import RESOURCES, ResourceTier, bundle_for, list_resources

router = APIRouter(prefix="/resources", tags=["resources"])


@router.get("")
def list_all(
    tier: Optional[ResourceTier] = Query(default=None),
    tag: Optional[str] = Query(default=None),
) -> List[dict]:
    return [r.to_dict() for r in list_resources(tier=tier, tag=tag)]


@router.get("/bundle/{level_or_tag}")
def bundle(level_or_tag: str) -> List[dict]:
    return [r.to_dict() for r in bundle_for(level_or_tag)]
