"""Legal retriever: FTS5 keyword search ranked by BM25 (stdlib only).

ponytail: FTS5 BM25 is the ceiling for this slice; upgrade path is
hybrid vector search (pgvector embeddings) + cross-encoder reranker
when the corpus outgrows keyword matching.
"""

from __future__ import annotations

import re
import sqlite3

from app.db import DEFAULT_DB_PATH, get_db

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")

SELECT = """
SELECT c.id AS chunk_id, c.document_id, d.title AS document_title,
    d.type AS document_type, d.number AS document_number, d.year AS document_year,
    c.article, c.paragraph, c.topic, c.content,
    d.official_url, c.source_url,
    bm25(legal_chunks_fts) AS score
FROM legal_chunks_fts
JOIN legal_chunks c ON c.id = legal_chunks_fts.chunk_id
JOIN legal_documents d ON d.id = c.document_id
WHERE legal_chunks_fts MATCH ?
ORDER BY score LIMIT ?
"""


def sanitize(query: str) -> list[str]:
    return _TOKEN_RE.findall(query.lower())


def _run(conn: sqlite3.Connection, fts_q: str, limit: int) -> list[dict]:
    return [dict(r) for r in conn.execute(SELECT, (fts_q, limit))]


def search_law(query: str, limit: int = 5, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    tokens = [replacement for token in sanitize(query or "")
              for replacement in (("upah", "minimum", "provinsi") if token == "ump" else (token,))]
    if not tokens:
        return []
    conn = get_db(db_path)
    try:
        strict = " AND ".join(f"{t}*" for t in tokens)
        rows = _run(conn, strict, limit)
        if not rows and len(tokens) > 1:  # fall back to individual word matches
            rows = _run(conn, " OR ".join(f"{t}*" for t in tokens), limit)
        return rows
    finally:
        conn.close()
