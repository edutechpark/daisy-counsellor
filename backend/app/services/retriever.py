"""Retriever — 코사인 유사도 기반 검증된 콘텐츠 검색.

설계:
- 인덱스는 DB(Document/Chunk) + in-memory 캐시.
- Phase 2.5: in-memory 선형 스캔 (<1000 chunks). Phase 3: FAISS / pgvector 권고.
- 임베딩 일치 확인: 인덱스 시점 embedder_name과 현재 embedder가 다르면 stale flag.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Chunk, Document
from app.safety.embedder import Embedder, cosine_sim, get_embedder
from app.services.rag_seed import SeedDoc, chunk_seed_docs, collect_seed_docs

_log = logging.getLogger("counsellor.retriever")


@dataclass
class RetrievedChunk:
    chunk_id: int
    document_id: int
    source_id: str
    source_type: str
    title: str
    text: str
    score: float
    metadata: dict


class Retriever:
    def __init__(self, embedder: Optional[Embedder] = None) -> None:
        self._embedder = embedder
        # in-memory: list of (chunk_id, doc, vec)
        self._cache: List[Tuple[Chunk, Document, List[float]]] = []
        self._cached_embedder_name: Optional[str] = None

    @property
    def embedder(self) -> Embedder:
        if self._embedder is None:
            self._embedder = get_embedder()
        return self._embedder

    def reindex(self, db: Session) -> dict:
        """DB의 모든 SeedDoc을 재인덱싱. idempotent."""
        emb = self.embedder
        seed_docs = collect_seed_docs()
        chunked = chunk_seed_docs(seed_docs)

        # 기존 인덱스 삭제 (upsert 단순화)
        db.query(Chunk).delete()
        db.query(Document).delete()
        db.flush()

        # 도큐먼트 upsert
        doc_by_source: dict = {}
        for sd in seed_docs:
            d = Document(
                source_id=sd.source_id,
                source_type=sd.source_type,
                title=sd.title,
                text=sd.text,
                metadata_json=json.dumps(sd.metadata or {}, ensure_ascii=False),
            )
            db.add(d)
            db.flush()
            doc_by_source[sd.source_id] = d

        # chunks 배치 임베딩
        chunk_texts = [ch for _, _, ch in chunked]
        if not chunk_texts:
            db.commit()
            return {"documents": 0, "chunks": 0, "embedder": emb.name}
        embeddings = emb.embed(chunk_texts)

        for (sd, idx, ch_text), vec in zip(chunked, embeddings):
            d = doc_by_source[sd.source_id]
            tags = (sd.metadata or {}).get("tags", [])
            c = Chunk(
                document_id=d.id,
                chunk_index=idx,
                text=ch_text,
                embedding_json=json.dumps(vec),
                embedder_name=emb.name,
                embedder_dim=emb.dim or len(vec),
                tags_json=json.dumps(tags, ensure_ascii=False),
            )
            db.add(c)

        db.commit()
        # 캐시 무효화
        self._cache.clear()
        self._cached_embedder_name = None
        return {
            "documents": len(seed_docs),
            "chunks": len(chunked),
            "embedder": emb.name,
        }

    def _load_cache(self, db: Session) -> None:
        if self._cache and self._cached_embedder_name == self.embedder.name:
            return
        stmt = select(Chunk, Document).join(Document, Chunk.document_id == Document.id)
        rows = db.execute(stmt).all()
        cache: List[Tuple[Chunk, Document, List[float]]] = []
        for chunk, doc in rows:
            if chunk.embedder_name != self.embedder.name:
                # stale: embedder가 바뀌었으면 무시 (reindex 필요)
                continue
            try:
                vec = json.loads(chunk.embedding_json)
            except json.JSONDecodeError:
                continue
            cache.append((chunk, doc, vec))
        self._cache = cache
        self._cached_embedder_name = self.embedder.name

    def search(
        self,
        db: Session,
        *,
        query: str,
        top_k: int = 3,
        min_score: float = 0.2,
        source_types: Optional[List[str]] = None,
    ) -> List[RetrievedChunk]:
        if not query or not query.strip():
            return []
        self._load_cache(db)
        if not self._cache:
            return []

        q_vec = self.embedder.embed_one(query)
        scored: List[Tuple[float, Chunk, Document]] = []
        for chunk, doc, vec in self._cache:
            if source_types and doc.source_type not in source_types:
                continue
            sim = cosine_sim(q_vec, vec)
            if sim < min_score:
                continue
            scored.append((sim, chunk, doc))

        scored.sort(key=lambda t: t[0], reverse=True)
        results: List[RetrievedChunk] = []
        for sim, chunk, doc in scored[:top_k]:
            try:
                meta = json.loads(doc.metadata_json or "{}")
            except json.JSONDecodeError:
                meta = {}
            results.append(RetrievedChunk(
                chunk_id=chunk.id,
                document_id=doc.id,
                source_id=doc.source_id,
                source_type=doc.source_type,
                title=doc.title,
                text=chunk.text,
                score=round(sim, 4),
                metadata=meta,
            ))
        return results

    def stats(self, db: Session) -> dict:
        n_docs = db.query(Document).count()
        n_chunks = db.query(Chunk).count()
        return {
            "documents": n_docs,
            "chunks": n_chunks,
            "embedder": self.embedder.name,
            "embedder_dim": self.embedder.dim,
        }


_singleton: Optional[Retriever] = None


def get_retriever() -> Retriever:
    global _singleton
    if _singleton is None:
        _singleton = Retriever()
    return _singleton


def reset_retriever() -> None:
    global _singleton
    _singleton = None
