"""Seed PP 35/2021 corpus into SQLite + FTS5. Stdlib only.

Usage: python3 scripts/seed_corpus.py [db_path]
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db, init_db  # noqa: E402

SEED_PATH = ROOT / "data" / "seeds" / "pp_35_2021.json"
DEFAULT_DB_PATH = str(ROOT / "data" / "teman_kerja.db")


def seed(db_path: str = DEFAULT_DB_PATH) -> tuple[int, int]:
    payload = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    doc, chunks = payload["document"], payload["chunks"]
    conn = init_db(db_path)
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO legal_documents"
            " (id, title, type, number, year, official_url, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (doc["id"], doc["title"], doc["type"], doc["number"],
             doc["year"], doc["official_url"], doc["status"]),
        )
        conn.execute("DELETE FROM legal_chunks WHERE document_id = ?", (doc["id"],))
        conn.executemany(
            "INSERT INTO legal_chunks"
            " (id, document_id, article, paragraph, topic, content, source_url)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(c["chunk_id"], doc["id"], c["article"], c.get("paragraph", ""),
              c["topic"], c["content"], c["source_url"]) for c in chunks],
        )
        # Rebuild FTS from base table so the index can never drift.
        conn.execute("DELETE FROM legal_chunks_fts")
        conn.execute(
            "INSERT INTO legal_chunks_fts (chunk_id, article, topic, content)"
            " SELECT id, article, topic, content FROM legal_chunks"
        )
    n_docs = conn.execute("SELECT COUNT(*) FROM legal_documents").fetchone()[0]
    n_chunks = conn.execute("SELECT COUNT(*) FROM legal_chunks").fetchone()[0]
    conn.close()
    return n_docs, n_chunks


def main() -> None:
    db_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB_PATH
    n_docs, n_chunks = seed(db_path)
    print(f"Seeded {n_docs} document(s), {n_chunks} chunk(s) -> {db_path}")


if __name__ == "__main__":
    main()
