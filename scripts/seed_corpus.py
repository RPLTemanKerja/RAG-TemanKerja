"""Seed legal corpus into SQLite + FTS5. Stdlib only.

Usage: python3 scripts/seed_corpus.py [db_path]

Seeds every data/seeds/*.json file (sorted by name).
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db, init_db  # noqa: E402

SEED_DIR = ROOT / "data" / "seeds"
DEFAULT_DB_PATH = str(ROOT / "data" / "teman_kerja.db")


def _content_hash(chunk: dict) -> str:
    raw = f"{chunk['article']}|{chunk.get('paragraph', '')}|{chunk['content']}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _seed_one(conn, payload: dict) -> int:
    doc, chunks = payload["document"], payload["chunks"]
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
        " (id, document_id, article, paragraph, topic, content, source_url,"
        " verified_at, text_version, related_decisions, verification_note, content_hash)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(c["chunk_id"], doc["id"], c["article"], c.get("paragraph", ""),
          c["topic"], c["content"], c["source_url"],
          c.get("verified_at", ""), c.get("text_version", ""),
          json.dumps(c.get("related_decisions") or [], ensure_ascii=False),
          c.get("verification_note", ""), _content_hash(c)) for c in chunks],
    )
    return len(chunks)


def seed(db_path: str = DEFAULT_DB_PATH) -> tuple[int, int]:
    payloads = [json.loads(p.read_text(encoding="utf-8"))
                for p in sorted(SEED_DIR.glob("*.json"))]
    conn = init_db(db_path)
    with conn:
        total_chunks = sum(_seed_one(conn, payload) for payload in payloads)
        # C5: trigger `legal_chunks_ai`/`_ad`/`_au` kini menjaga FTS secara
        # otomatis, sehingga rebuild manual di sini TIDAK diperlukan lagi dan
        # justru berbahaya: `DELETE FROM legal_chunks_fts` akan menghapus index
        # untuk chunk yang tidak di-seed ulang.
        # Rebuild dipertahankan hanya sebagai jaring pengaman untuk DB lama yang
        # dibuat sebelum trigger ada -- dilakukan dengan menyisipkan ulang isi
        # yang belum terindeks, bukan menghapus semuanya.
        conn.execute(
            "INSERT INTO legal_chunks_fts (chunk_id, article, topic, content)"
            " SELECT id, article, topic, content FROM legal_chunks"
            " WHERE id NOT IN (SELECT chunk_id FROM legal_chunks_fts)"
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
