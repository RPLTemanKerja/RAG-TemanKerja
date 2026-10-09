"""Step 2 verification: legal retriever (FTS5 BM25 + sanitizer). Stdlib only.

Usage: python3 tests/test_step2.py  (exit code 0 on success)
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.retriever import search_law  # noqa: E402

DB = str(ROOT / "data" / "teman_kerja.db")


def articles(rows):
    return [r["article"] for r in rows]


def main() -> None:
    r = search_law("pesangon masa kerja 3 tahun", db_path=DB)
    assert r, "a) no results for pesangon query"
    assert r[0]["article"] == "Pasal 40", f"a) top={articles(r)}"
    print("a) pesangon ->", articles(r))

    r = search_law("kontrak habis uang kompensasi", db_path=DB)
    assert r, "b) no results for kompensasi query"
    assert articles(r)[0] in ("Pasal 15", "Pasal 16"), f"b) top={articles(r)}"
    print("b) kompensasi ->", articles(r))

    r = search_law("SP3 langsung phk surat peringatan", db_path=DB)
    assert r, "c) no results for SP3 query"
    assert r[0]["article"] == "Pasal 52", f"c) top={articles(r)}"
    print("c) SP3 ->", articles(r))

    r = search_law("resep rendang padang enak", db_path=DB)
    assert r == [], f"d) expected [], got {articles(r)}"
    print("d) out-of-scope -> []")

    r = search_law("di-PHK??? (tanpa surat)", db_path=DB)  # must not raise FTS syntax error
    assert r, "e) no results for noisy PHK query"
    assert any(a in articles(r) for a in ("Pasal 37", "Pasal 38", "Pasal 40")), (
        f"e) got {articles(r)}"
    )
    print("e) noisy ->", articles(r))

    r0 = search_law("pesangon masa kerja 3 tahun", db_path=DB)
    assert set(r0[0]) >= {"chunk_id", "document_id", "document_title", "document_type",
                          "document_number", "document_year", "article", "paragraph",
                          "topic", "content", "official_url", "source_url", "score"}, (
        f"missing keys: {sorted(r0[0])}")
    print("fields ok ->", sorted(r0[0]))
    print("STEP 2 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
