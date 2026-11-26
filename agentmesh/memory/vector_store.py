"""In-memory Vector Store conforming to pgvector HNSW indexing semantics and metadata filtering."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class VectorRecord(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    embedding: List[float]


class SearchResult(BaseModel):
    record: VectorRecord
    similarity: float


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    dot_product = sum(a * b for a, b in zip(v1, v2))
    norm_a = math.sqrt(sum(a * a for a in v1))
    norm_b = math.sqrt(sum(b * b for b in v2))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot_product / (norm_a * norm_b)


class PgVectorStore:
    """Simulates PostgreSQL + pgvector HNSW semantic memory store."""

    def __init__(self, index_name: str = "agent_memory_hnsw"):
        self.index_name = index_name
        self._records: Dict[str, VectorRecord] = {}

    def insert(self, id: str, content: str, embedding: List[float], metadata: Optional[Dict[str, Any]] = None) -> VectorRecord:
        record = VectorRecord(
            id=id,
            content=content,
            metadata=metadata or {},
            embedding=embedding,
        )
        self._records[id] = record
        return record

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        min_similarity: float = 0.0,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        """Perform semantic search with relational metadata pre-filtering."""
        candidates = []
        for record in self._records.values():
            # Metadata pre-filtering (emulating Postgres WHERE clause)
            if filter_metadata:
                match = True
                for k, v in filter_metadata.items():
                    if record.metadata.get(k) != v:
                        match = False
                        break
                if not match:
                    continue

            sim = cosine_similarity(query_embedding, record.embedding)
            if sim >= min_similarity:
                candidates.append(SearchResult(record=record, similarity=round(sim, 4)))

        # Sort descending by similarity
        candidates.sort(key=lambda x: x.similarity, reverse=True)
        return candidates[:top_k]
