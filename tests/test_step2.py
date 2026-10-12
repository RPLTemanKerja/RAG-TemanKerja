"""Step 2 verification: legal retriever (FTS5 BM25 + sanitizer). Stdlib only.

Usage: python3 tests/test_step2.py  (exit code 0 on success)
"""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import seed_corpus  # noqa: E402
from app.retriever import search_law  # noqa: E402


def articles(rows):
    return [r["article"] for r in rows]


def ids(rows):
    return [r["chunk_id"] for r in rows]


def main() -> None:
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "fixture.db")
        assert seed_corpus.seed(db) == (3, 33)

        r = search_law("pesangon masa kerja 3 tahun", db_path=db)
        assert r, "a) no results for pesangon query"
        # Pesangon diatur di dua sumber yang sama-sama valid: Pasal 156 UU 6/2023
        # (induk) dan Pasal 40 PP 35/2021 (pelaksana). Keduanya harus di top-2.
        assert r[0]["article"] in ("Pasal 40", "Pasal 156"), f"a) top={articles(r)}"
        assert {"Pasal 40", "Pasal 156"} <= set(articles(r)[:2]), f"a) top2={articles(r)}"
        print("a) pesangon ->", articles(r))

        for query in ("UMP", "ump", "UMP?"):
            r = search_law(query, db_path=db)
            assert ids(r[:1]) == ["uu6-2023-pasal-88c"], f"b) {query} -> {ids(r)}"
            print(f"b) {query} ->", ids(r[:1]))

        for query, expected in (
            ("cuti haid", "uu13-2003-pasal-81"),
            ("K3", "uu13-2003-pasal-86"),
            ("hak membentuk bergabung serikat", "uu13-2003-pasal-104"),
        ):
            r = search_law(query, limit=3, db_path=db)
            assert expected in ids(r), f"P2 {query!r} top3={ids(r)}"
            print(f"P2 {query} ->", ids(r))

        r = search_law("alih daya", limit=2, db_path=db)
        assert {"uu6-2023-pasal-64", "uu6-2023-pasal-66"} <= set(ids(r)), f"c) top2={ids(r)}"
        print("c) alih daya ->", ids(r))

        r = search_law("kontrak habis uang kompensasi", db_path=db)
        assert r, "d) no results for kompensasi query"
        assert articles(r)[0] in ("Pasal 15", "Pasal 16"), f"d) top={articles(r)}"
        print("d) kompensasi ->", articles(r))

        r = search_law("SP3 langsung phk surat peringatan", db_path=db)
        assert r, "e) no results for SP3 query"
        assert r[0]["article"] == "Pasal 52", f"e) top={articles(r)}"
        print("e) SP3 ->", articles(r))

        r = search_law("resep rendang padang enak", db_path=db)
        assert r == [], f"f) expected [], got {articles(r)}"
        print("f) out-of-scope -> []")

        r = search_law("di-PHK??? (tanpa surat)", limit=3, db_path=db)
        assert "uu6-2023-pasal-154a" in ids(r), f"g) top3={ids(r)}"
        print("g) noisy ->", ids(r))

        r0 = search_law("pesangon masa kerja 3 tahun", db_path=db)
        assert set(r0[0]) >= {"chunk_id", "document_id", "document_title", "document_type",
                              "document_number", "document_year", "article", "paragraph",
                              "topic", "content", "official_url", "source_url", "score"}, (
            f"missing keys: {sorted(r0[0])}")
        print("fields ok ->", sorted(r0[0]))
    print("STEP 2 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
