"""RAG Document/Chunk — 검증된 콘텐츠 인덱스.

설계:
- Document = 원본 출처(활동, 심리교육, reference 발화 등) 단위.
- Chunk = 검색 단위. 한 Document를 의미 단위로 분할.
- 임베딩은 Chunk.embedding_json (list[float] 직렬화).
- ⚠️ Source 검증 원칙: 임베딩 인덱스에 들어가는 콘텐츠는 *항상* 검증된 자료에서만.
  학생 발화, LLM 생성물은 절대 인덱싱 금지.

근거:
- ref/01_research_overview.md §1.3 NAVER RAG 연구 (Empathy 96% vs 4%).
- ref/05_architecture_recommendations.md §5.5 — RAG 한국어 + multi-stressor.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Document(Base):
    __tablename__ = "rag_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    # 예: "activity:box_breathing_4" | "psyedu:cbt_thoughts" | "crisis_script:CR-CRS-01" | "reference:safe_001"
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # activity | psyedu | crisis_script | reference_safe | reference_risk
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class Chunk(Base):
    __tablename__ = "rag_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("rag_documents.id"), nullable=False, index=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_json: Mapped[str] = mapped_column(Text, nullable=False)
    embedder_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    embedder_dim: Mapped[int] = mapped_column(Integer, nullable=False)
    tags_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
