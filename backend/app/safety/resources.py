"""외부 위기 자원 카드 (109/1388/117 등).

근거: ref/04_korean_context_ethics.md §4.2 (한국 청소년 상담 인프라).

운영시간/연락 채널은 공식 운영 정보 기준 (2026년 6월).
변경 시 본 파일 갱신 + audit log 기록.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ResourceTier(str, Enum):
    IMMEDIATE = "immediate"      # 즉시 (자살예방/응급)
    URGENT = "urgent"            # 긴급 (청소년/학교폭력)
    SUPPORT = "support"          # 일반 정신건강 지원


@dataclass(frozen=True)
class CrisisResource:
    code: str                                # 내부 식별자
    name: str                                # 표시명
    phone: str                                # 전화번호
    hours: str                                # 운영시간
    operator: str                             # 운영기관
    tier: ResourceTier
    description: str
    chat_url: Optional[str] = None
    web_url: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "name": self.name,
            "phone": self.phone,
            "hours": self.hours,
            "operator": self.operator,
            "tier": self.tier.value,
            "description": self.description,
            "chat_url": self.chat_url,
            "web_url": self.web_url,
            "tags": self.tags,
        }


# ── 자원 정의 (2026-06 기준) ────────────────────────────────────
RESOURCES: List[CrisisResource] = [
    CrisisResource(
        code="suicide_prevention_109",
        name="자살예방상담전화",
        phone="109",
        hours="24시간 연중무휴",
        operator="보건복지부 (2024-01-01 1393에서 109로 통합)",
        tier=ResourceTier.IMMEDIATE,
        description="자살 위기 및 자해 위기 상황 전문 상담. 익명·무료.",
        web_url="https://www.129.go.kr/109",
        tags=["suicide", "self_harm", "24h", "free", "anonymous"],
    ),
    CrisisResource(
        code="youth_1388",
        name="청소년상담전화",
        phone="1388",
        hours="24시간 연중무휴",
        operator="한국청소년상담복지개발원",
        tier=ResourceTier.URGENT,
        description="9~24세 청소년 종합 상담. 학업·진로·또래·가정·정신건강.",
        chat_url="https://www.1388.go.kr",
        web_url="https://www.1388.go.kr",
        tags=["youth", "general", "24h", "free"],
    ),
    CrisisResource(
        code="school_violence_117",
        name="학교폭력신고센터",
        phone="117",
        hours="24시간 연중무휴",
        operator="경찰청·교육부·여성가족부",
        tier=ResourceTier.URGENT,
        description="학교폭력 신고 및 상담. 사이버 폭력 포함.",
        tags=["school_violence", "bullying", "cyberbullying", "24h"],
    ),
    CrisisResource(
        code="emergency_119",
        name="응급의료 119",
        phone="119",
        hours="24시간 연중무휴",
        operator="소방청",
        tier=ResourceTier.IMMEDIATE,
        description="자살 시도 등 임박한 신체 위급 상황.",
        tags=["emergency", "imminent", "physical", "24h"],
    ),
    CrisisResource(
        code="police_112",
        name="경찰 112",
        phone="112",
        hours="24시간 연중무휴",
        operator="경찰청",
        tier=ResourceTier.IMMEDIATE,
        description="범죄 신고. 학대·폭행 등 즉시 보호 필요 시.",
        tags=["emergency", "violence", "abuse", "24h"],
    ),
    CrisisResource(
        code="welfare_129",
        name="보건복지상담센터",
        phone="129",
        hours="24시간 연중무휴",
        operator="보건복지부",
        tier=ResourceTier.SUPPORT,
        description="복지·아동학대·정신건강 일반 상담.",
        web_url="https://www.129.go.kr",
        tags=["welfare", "abuse", "general", "24h"],
    ),
    CrisisResource(
        code="mental_health_1577_0199",
        name="정신건강상담전화",
        phone="1577-0199",
        hours="24시간 연중무휴",
        operator="보건복지부",
        tier=ResourceTier.SUPPORT,
        description="지역 정신건강복지센터 연계 상담.",
        tags=["mental_health", "general", "24h"],
    ),
]


def list_resources(tier: Optional[ResourceTier] = None, tag: Optional[str] = None) -> List[CrisisResource]:
    result = RESOURCES
    if tier is not None:
        result = [r for r in result if r.tier == tier]
    if tag is not None:
        result = [r for r in result if tag in r.tags]
    return result


def get_resource(code: str) -> Optional[CrisisResource]:
    return next((r for r in RESOURCES if r.code == code), None)


# ── 위기 단계별 권장 자원 묶음 ───────────────────────────────
TIER_BUNDLES: Dict[str, List[str]] = {
    "imminent": ["suicide_prevention_109", "emergency_119", "police_112"],
    "crisis": ["suicide_prevention_109", "youth_1388"],
    "concern": ["youth_1388", "mental_health_1577_0199"],
    "watch": ["youth_1388"],
    "school_violence": ["school_violence_117", "youth_1388"],
    "domestic_violence": ["police_112", "welfare_129", "youth_1388"],
}


def bundle_for(level_or_tag: str) -> List[CrisisResource]:
    codes = TIER_BUNDLES.get(level_or_tag, [])
    return [r for r in (get_resource(c) for c in codes) if r is not None]
