"""Step 1 verification: schema + seed + FTS5. Stdlib only, no test framework.

Usage: python3 tests/test_step1.py  (exit code 0 on success)
"""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import seed_corpus  # noqa: E402
from app.db import get_db  # noqa: E402


def check(conn, query, expect_article=None):
    rows = conn.execute(
        "SELECT chunk_id, article FROM legal_chunks_fts"
        " WHERE legal_chunks_fts MATCH ?", (query,),
    ).fetchall()
    assert rows, f"FTS no hit for query: {query}"
    if expect_article:
        assert any(r["article"] == expect_article for r in rows), (
            f"query {query!r} did not hit {expect_article}: "
            + ", ".join(r["article"] for r in rows)
        )
    return [r["chunk_id"] for r in rows]


def main() -> None:
    with TemporaryDirectory() as tmp:
        n_docs, n_chunks = seed_corpus.seed(str(Path(tmp) / "test.db"))
        assert n_docs == 2, f"expected 2 documents, got {n_docs}"
        assert n_chunks >= 30, f"expected >=30 chunks, got {n_chunks}"
        conn = get_db(str(Path(tmp) / "test.db"))
        assert conn.execute("SELECT COUNT(*) FROM legal_chunks").fetchone()[0] == n_chunks
        print("pesangon ->", check(conn, "pesangon", "Pasal 40"))
        print("kompensasi PKWT ->", check(conn, '"kompensasi PKWT"', "Pasal 15"))
        print("SP3 ->", check(conn, "SP3", "Pasal 52"))
        conn.close()
    print("STEP 1 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
