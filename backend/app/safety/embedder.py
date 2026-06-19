"""Embedder 추상화 — L2 임베딩 유사도용.

기본은 HashEmbedder (의존성 없음, 문자 bigram bag of words → 해시 투영).
SentenceTransformer / OpenAI 임베더는 optional. 환경변수로 선택.

근거: ref/01_research_overview.md §1.3 (NAVER RAG 연구 — all-MiniLM-L12-v2 384d).
한국어 청소년 데이터에선 paraphrase-multilingual-MiniLM-L12-v2 권장.
"""

from __future__ import annotations

import hashlib
import math
import os
from abc import ABC, abstractmethod
from typing import List, Optional


Vector = List[float]


def cosine_sim(a: Vector, b: Vector) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na <= 0 or nb <= 0:
        return 0.0
    return dot / (na * nb)


class Embedder(ABC):
    name: str = "abstract"
    dim: int = 0

    @abstractmethod
    def embed(self, texts: List[str]) -> List[Vector]:
        ...

    def embed_one(self, text: str) -> Vector:
        return self.embed([text])[0]


class HashEmbedder(Embedder):
    """문자 bigram bag → hashed vector. 결정론적, 의존성 없음.

    의미 paraphrase는 잘 못 잡지만 문자 중복은 안정적으로 잡음.
    Phase 2.5의 시드 fallback. 실제 배포에선 SentenceTransformer 권장.
    """

    name = "hash"

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def _embed_one(self, text: str) -> Vector:
        vec = [0.0] * self.dim
        text = (text or "").lower().strip()
        if not text:
            return vec
        # 문자 2-gram + 3-gram (한국어 공통 어미·조사로 인한 spurious 유사도 회피).
        # 1-gram은 의도적으로 제외 — 한국어에서 "다/어/는" 등이 너무 자주 등장해 변별력 저하.
        tokens = []
        for n in (2, 3):
            for i in range(len(text) - n + 1):
                tokens.append(text[i : i + n])
        for tok in tokens:
            h = int(hashlib.md5(tok.encode("utf-8")).hexdigest()[:8], 16) % self.dim
            vec[h] += 1.0
        # L2 정규화
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec

    def embed(self, texts: List[str]) -> List[Vector]:
        return [self._embed_one(t) for t in texts]


class SentenceTransformerEmbedder(Embedder):
    """sentence-transformers 기반. Optional dep.

    설치: pip install -e ".[ml]"
    환경변수:
      COUNSELLOR_ST_MODEL (default: paraphrase-multilingual-MiniLM-L12-v2)
    """

    name = "sentence_transformer"

    def __init__(self, model_name: Optional[str] = None) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except ImportError as e:
            raise RuntimeError(
                "sentence-transformers 미설치. pip install -e \".[ml]\""
            ) from e
        self._model = SentenceTransformer(
            model_name or os.environ.get("COUNSELLOR_ST_MODEL") or "paraphrase-multilingual-MiniLM-L12-v2"
        )
        self.dim = self._model.get_sentence_embedding_dimension()

    def embed(self, texts: List[str]) -> List[Vector]:
        embs = self._model.encode(texts, normalize_embeddings=True)
        return [list(map(float, e)) for e in embs]


_singleton: Optional[Embedder] = None


def get_embedder() -> Embedder:
    """환경변수 COUNSELLOR_EMBEDDER 로 선택. 싱글톤."""
    global _singleton
    if _singleton is not None:
        return _singleton
    name = (os.environ.get("COUNSELLOR_EMBEDDER") or "hash").lower()
    if name == "hash":
        _singleton = HashEmbedder()
    elif name in ("st", "sentence_transformer", "sentence-transformers"):
        _singleton = SentenceTransformerEmbedder()
    else:
        raise ValueError(f"unknown embedder: {name}")
    return _singleton


def reset_embedder() -> None:
    """테스트용 — 싱글톤 리셋."""
    global _singleton
    _singleton = None
