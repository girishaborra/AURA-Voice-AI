"""Long-term memory. Facts are stored in SQLite and added to the prompt when relevant.

Phase 1 (this file): simple keyword-overlap ranking.
Later phase: replace relevant_memories() with semantic search using ChromaDB embeddings.
"""

import re
from typing import Dict, List

import database


def _words(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def save_memory(fact: str) -> int:
    return database.add_memory(fact.strip())


def relevant_memories(query: str, limit: int = 8) -> List[Dict]:
    """Return the memories that share the most words with the query (newest first on ties)."""
    memories = database.list_memories()
    query_words = _words(query)
    ranked = sorted(
        memories,
        key=lambda m: (len(query_words & _words(m["content"])), m["id"]),
        reverse=True,
    )
    return ranked[:limit]


def format_for_prompt(query: str) -> str:
    memories = relevant_memories(query)
    if not memories:
        return "(nothing saved yet)"
    return "\n".join("- " + m["content"] for m in memories)
