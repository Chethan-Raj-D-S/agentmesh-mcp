"""Researcher specialist retrieving semantic context from the pgvector memory store."""
from __future__ import annotations

from typing import Any, Dict, List
from agentmesh.memory.vector_store import PgVectorStore
from agentmesh.specialists.base import BaseSpecialist
from agentmesh.state import AgentState


class ResearcherSpecialist(BaseSpecialist):
    def __init__(self, vector_store: PgVectorStore):
        super().__init__(
            name="researcher",
            description="Searches long-term semantic knowledge in the pgvector memory store."
        )
        self.vector_store = vector_store

    async def execute(self, state: AgentState) -> Dict[str, Any]:
        # Generate mock query embedding based on prompt terms
        query_emb = [0.12, 0.45, 0.88, 0.05, 0.33]
        results = self.vector_store.search(query_embedding=query_emb, top_k=3)

        retrieved_items = [
            {"id": res.record.id, "content": res.record.content, "similarity": res.similarity}
            for res in results
        ]

        result_payload = {
            "query": state.user_prompt,
            "matched_records": retrieved_items,
            "count": len(retrieved_items),
        }

        state.scratchpad["retrieved_context"] = result_payload
        summary = "; ".join([r['content'] for r in retrieved_items]) if retrieved_items else "No relevant records found."
        state.add_message(
            role="assistant",
            content=f"Researcher retrieved {len(retrieved_items)} relevant items from pgvector: {summary}",
            name=self.name,
        )
        return result_payload
