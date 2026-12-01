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

        # P1.1 ambang relevansi: pertanyaan di luar ranah TIDAK boleh menghasilkan
        # pasal, karena tanpa ambang semuanya dijawab grounded_answer.
        for out_of_scope in ("cara membuat kue bolu", "jadwal bola malam ini",
                             "harga emas hari ini", "resep ayam geprek"):
            r = search_law(out_of_scope, db_path=db)
            assert r == [], f"h) out-of-scope {out_of_scope!r} -> {ids(r)}"
        print("h) ambang relevansi menolak pertanyaan di luar ranah")

        # ...tetapi pertanyaan singkat yang SAH tetap harus terjawab. Ambang
        # berbasis skor BM25 saja akan menolaknya (skor -2.15 untuk "K3"),
        # karena itu relevansi diukur dari kata yang dikenal korpus.
        for in_scope, expected in (("K3", "uu13-2003-pasal-86"),
                                   ("pesangon", "uu6-2023-pasal-156"),
                                   ("UMP", "uu6-2023-pasal-88c"),
                                   ("lembur", "uu6-2023-pasal-78")):
            r = search_law(in_scope, db_path=db)
            assert r, f"i) in-scope {in_scope!r} -> []"
            assert expected in ids(r), f"i) {in_scope!r} -> {ids(r)}"
        print("i) pertanyaan singkat dalam ranah tetap terjawab")


        # BATAS YANG DIKETAHUI -- sengaja TIDAK di-assert, dicatat agar tidak
        # terlupakan. "siapa presiden indonesia" hanya menyisakan kata
        # "indonesia" yang dikenal korpus, sehingga skor relevansinya 0.50 --
        # sama persis dengan kasus SAH seperti "apa dasar hukum cuti haid" (0.50)
        # dan "kontrak habis uang kompensasi" (0.50). Tidak ada ambang tunggal
        # yang memisahkannya tanpa ikut menolak pertanyaan sah. Ini bukti terukur
        # bahwa retrieval leksikal punya batas -> alasan embedding ada di
        # product final (docs/ROADMAP.md F1).
        leaked = search_law("siapa presiden indonesia", db_path=db)
        print(f"j) BATAS DIKETAHUI: 'siapa presiden indonesia' -> {ids(leaked) or '[] (bersih)'}")

        # Pesan panjang yang WAJAR harus tetap menemukan pasal. Skor relevansi
        # dihitung per segmen karena pesan utuh mendilusi skor: sebelum
        # perbaikan, tiga pesan 29-48 kata semuanya menghasilkan 0 hasil.
        for label, long_query in (
            ("29 kata", "Saya sudah bekerja di perusahaan ini selama tiga tahun dengan status "
                        "PKWTT dan sekarang saya di-PHK secara sepihak tanpa alasan yang jelas. "
                        "Saya bingung harus bagaimana. Berapa pesangon saya?"),
            ("48 kata", "Selamat pagi, terima kasih sudah mau membantu saya. Saya seorang "
                        "pekerja di sebuah perusahaan swasta di Bandung. Sudah tiga tahun saya "
                        "bekerja di sana. Kemarin saya dipanggil HRD dan diberitahu bahwa saya "
                        "di-PHK. Mohon penjelasan mengenai hak pesangon saya."),
        ):
            r = search_law(long_query, db_path=db)
            assert r, f"k) pesan panjang {label} -> [] (regresi segmentasi)"
        print("k) pesan panjang natural tetap menemukan pasal")

        r0 = search_law("pesangon masa kerja 3 tahun", db_path=db)
        assert set(r0[0]) >= {"chunk_id", "document_id", "document_title", "document_type",
                              "document_number", "document_year", "article", "paragraph",
                              "topic", "content", "official_url", "source_url", "score"}, (
            f"missing keys: {sorted(r0[0])}")
        print("fields ok ->", sorted(r0[0]))
    print("STEP 2 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
