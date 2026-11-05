"""Verifikasi Tahap 2: B1 (stemming), B2 (pool/limit), B3 (stopword ranah),
B6 (multi-turn), B7 (guard klarifikasi), B8 (batas pesan & konkurensi).

Dijalankan mandiri: `python3 tests/test_step9.py`

B4 (filter status hukum) dan B5 (delimitasi konteks) diuji di test_step10.py
karena keduanya menyentuh skema/korpus, bukan hanya retrieval.

Batas yang TIDAK ditutup dan sengaja dicatat di sini:
  - Kueri awam yang seluruh kata pembedanya asing bagi korpus ("shift", "aturan")
    tetap ditolak. Percobaan fallback terbukti membuka kembali kebocoran B3.
    Batas ini dikunci sebagai asersi NON-blocking (B3.4).
"""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.rag import _search_evidence, generate_grounded_answer  # noqa: E402
from app.retriever import DOMAIN_GENERIC, search_law, stem_token  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402


def b1_stemming(db: str) -> None:
    """B1: kata berimbuhan harus menemukan pasal; kata mapan tidak boleh rusak."""
    for word in ("pesangonnya", "cutinya", "upahnya", "kompensasinya"):
        hits = search_law(word, limit=3, db_path=db)
        assert hits, f"B1: '{word}' -> 0 hasil"
    assert search_law("lemburan", limit=3, db_path=db), "B1: 'lemburan' -> 0 hasil"
    print("B1.1) pesangonnya/cutinya/upahnya/kompensasinya/lemburan menemukan pasal")

    # Kontrol anti-over-stem: kata yang sudah mapan tidak boleh berubah nasibnya.
    for word in ("perusahaan", "kesehatan", "keselamatan", "pekerjaan", "pesangon", "upah"):
        assert search_law(word, limit=3, db_path=db), f"B1: '{word}' mati (over-stem)"
    print("B1.2) perusahaan/kesehatan/keselamatan/pekerjaan tetap hidup (anti over-stem)")

    # Stemming kondisional: 'perusahaan' TIDAK boleh menjadi 'perusah'.
    assert stem_token("perusahaan", {"perusahaan"}) == "perusahaan"
    assert stem_token("lemburan", {"lembur"}) == "lembur"
    assert stem_token("pesangonnya", {"pesangon"}) == "pesangon"
    print("B1.3) sufiks kondisional hanya dipangkas bila dasar ada di kosakata")


def b2_pool(db: str) -> None:
    """B2: kandidat lebar lalu saring, dan limit akhir tetap dihormati."""
    for query, key in (("Berapa pesangon saya?", "pp35-2021-pasal-40"),
                       ("Apa itu PKWT?", "uu6-2023-pasal-56")):
        ids = [c["chunk_id"] for c in _search_evidence(query, None, db)]
        assert key in ids, f"B2: '{query}' kehilangan {key}; dapat {ids}"
    print("B2.1) chunk kunci masuk konteks untuk kueri wajar")

    for limit in (1, 3, 5):
        assert len(search_law("pesangon", limit=limit, db_path=db)) <= limit
    assert search_law("pesangon", limit=0, db_path=db) == []
    print("B2.2) limit akhir dihormati (termasuk 0)")


def b3_stopwords(db: str) -> None:
    """B3: klausa pembuka tidak boleh meloloskan pertanyaan di luar ranah."""
    leaks = [
        "Saya pekerja tetap, bagaimana cara daftar CPNS tahun ini?",
        "Pengusaha saya baik, bagaimana resep membuat kue bolu?",
        "Saya buruh pabrik, berapa harga bitcoin sekarang?",
    ]
    for query in leaks:
        assert search_law(query, limit=3, db_path=db) == [], f"B3 bocor: {query}"
    print("B3.1) 3 kueri luar ranah berklausa pembuka -> 0 hasil")

    # Kontrol: kueri sah yang seluruhnya kata ranah generik tidak boleh mati.
    for query in ("hak pekerja", "hubungan kerja", "perjanjian kerja",
                  "perusahaan", "pekerja"):
        assert search_law(query, limit=3, db_path=db), f"B3: '{query}' mati"
    print("B3.2) kueri sah tetap hidup (termasuk yang seluruhnya kata generik)")

    assert "pekerja" in DOMAIN_GENERIC and "kerja" in DOMAIN_GENERIC
    print("B3.3) DOMAIN_GENERIC terpisah dari STOPWORDS (kata tetap dipakai untuk FTS)")

    # BATAS: kata pembeda yang seluruhnya asing bagi korpus tetap ditolak.
    # Tidak di-assert sebagai keberhasilan -- dicatat agar tidak terlupakan.
    gap = search_law("Saya pekerja shift, bagaimana aturan waktu kerja?", limit=3, db_path=db)
    print(f"B3.4) BATAS DIKETAHUI: kueri dengan kata pembeda asing ('shift','aturan') "
          f"-> {len(gap)} hasil [tidak di-assert; butuh embedding, ROADMAP F1]")


def b6_multiturn(db: str) -> None:
    """B6: follow-up memakai riwayat; pesan mandiri tidak berubah."""
    history = [
        {"role": "user", "content": "Kontrak PKWT saya habis dan saya belum menerima uang kompensasi."},
        {"role": "assistant", "content": "Saya memeriksa ketentuan kompensasi PKWT dari korpus."},
    ]
    for query in ("berapa besaran upah yang dipakai?", "apa kewajiban pengusaha?"):
        ids = [c["chunk_id"] for c in _search_evidence(query, history, db)]
        assert "pp35-2021-pasal-15" in ids, f"B6: '{query}' tidak memakai riwayat; dapat {ids}"
    print("B6.1) follow-up menemukan pasal kompensasi PKWT dari riwayat")

    for query in ("Berapa pesangon saya?", "Apa dasar hukum cuti haid?"):
        without = [c["chunk_id"] for c in _search_evidence(query, None, db)]
        empty = [c["chunk_id"] for c in _search_evidence(query, [], db)]
        assert without == empty, f"B6.3: '{query}' berubah karena riwayat kosong"
    print("B6.2) pesan mandiri tidak terpengaruh riwayat kosong")

    # Regresi R04: bergantung pada fallback riwayat.
    ids = [c["chunk_id"] for c in _search_evidence("berapa hitungannya?", history, db)]
    assert "pp35-2021-pasal-15" in ids, f"B6 regresi R04: {ids}"
    print("B6.3) R04 (berapa hitungannya?) tetap lulus")


def b7_clarification_guard(db: str) -> None:
    """B7: guard tidak boleh dibatalkan oleh klarifikasi sistem sendiri."""
    llm = lambda _: "Pengusaha wajib membayar uang pesangon.\n[CITED_CHUNKS: pp35-2021-pasal-40]"
    q1 = "Bagaimana hak cuti melahirkan menurut Pasal 82 setelah UU 4 Tahun 2024?"
    r1 = generate_grounded_answer(q1, db_path=db, llm_fn=lambda _: "x")
    assert r1["answer_kind"] == "insufficient_evidence"
    history = [{"role": "user", "content": q1},
               {"role": "assistant", "content": r1["assistant_message"]}]
    r2 = generate_grounded_answer("Saya pekerja PKWTT dengan masa kerja 3 tahun.",
                                  history=history, db_path=db, llm_fn=llm)
    assert r2["answer_kind"] == "insufficient_evidence", r2["answer_kind"]
    print("B7.1) klarifikasi setelah penolakan TIDAK membatalkan guard")

    # Perilaku lama harus dipertahankan: follow-up tanpa topik setelah user
    # menyebut topik terlarang, meski belum ada balasan assistant.
    r3 = generate_grounded_answer("Apa hak saya?",
                                  history=[{"role": "user", "content": "APD helm proyek wajib disediakan?"}],
                                  db_path=db, llm_fn=llm)
    assert r3["answer_kind"] == "insufficient_evidence", r3["answer_kind"]
    print("B7.2) follow-up tanpa topik setelah topik terlarang tetap diblokir")

    for query in ("Bagaimana ketentuan APD di perusahaan?", "Bagaimana cuti melahirkan?"):
        r = generate_grounded_answer(query, db_path=db, llm_fn=llm)
        assert r["answer_kind"] == "insufficient_evidence", (query, r["answer_kind"])
    print("B7.3) guard topik terlarang tetap bekerja langsung")

    # Pertanyaan sah setelah penolakan tetap harus dilayani.
    good = lambda _: "Uang pesangon 4 bulan upah.\n[CITED_CHUNKS: pp35-2021-pasal-40]"
    ok = generate_grounded_answer("Sekarang saya mau tanya soal upah minimum provinsi.",
                                  history=history, db_path=db,
                                  llm_fn=lambda _: ("Gubernur menetapkan upah minimum provinsi.\n"
                                                    "[CITED_CHUNKS: uu6-2023-pasal-88c]"))
    assert ok["answer_kind"] in ("grounded_answer", "grounded_answer_partial"), ok["answer_kind"]
    print("B7.4) topik baru yang eksplisit tetap dilayani")


def b8_limits(db: str) -> None:
    """B8: batas panjang pesan dan konkurensi."""
    import app.server as server
    import app.rag as rag

    original = server.generate_grounded_answer
    server.DB_PATH = db
    srv = server.make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def chat(message: str) -> int:
        req = urllib.request.Request(f"{base}/api/v1/chat",
                                     data=json.dumps({"message": message}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status
        except urllib.error.HTTPError as exc:
            return exc.code

    try:
        assert chat("x" * 60000) == 400, "B8.1: pesan 60 KB harus ditolak"
        print(f"B8.1) pesan 60 KB -> 400 (batas {server.MAX_MESSAGE_CHARS} karakter)")

        slow_calls = []

        def slow(*args, **kwargs):
            slow_calls.append(1)
            time.sleep(1.2)
            return {"answer_kind": "insufficient_evidence", "assistant_message": "x",
                    "citations": [], "needs_clarification": False}

        server.generate_grounded_answer = slow
        results: list[int] = []

        def hit():
            results.append(chat("apa itu PHK"))

        threads = [threading.Thread(target=hit) for _ in range(server.MAX_CONCURRENT_LLM + 8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert 503 in results, f"B8.2: tidak ada 503; hasil={results}"
        assert 200 in results, f"B8.2: tidak ada yang dilayani; hasil={results}"
        assert all(code in (200, 503) for code in results), results
        print(f"B8.2) {len(results)} permintaan paralel (batas {server.MAX_CONCURRENT_LLM}) "
              f"-> {results.count(200)} dilayani, {results.count(503)} ditolak jujur, "
              f"0 menggantung")
    finally:
        server.generate_grounded_answer = original
        srv.shutdown()


def main() -> None:
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "step9.db")
        seed(db)
        b1_stemming(db)
        b2_pool(db)
        b3_stopwords(db)
        b6_multiturn(db)
        b7_clarification_guard(db)
        b8_limits(db)
    print("STEP 9 (TAHAP 2: B1-B3, B6-B8) VERIFICATION: PASS")


if __name__ == "__main__":
    main()
