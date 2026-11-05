"""Verifikasi Tahap 1: A1 (angka & peraturan), A2 (ayat), A3 (gerbang klaim), A4 (rekonsiliasi draf).

Dijalankan mandiri: `python3 tests/test_step8.py`

Konteks: setiap butir di bawah menutup temuan audit yang DULU terbukti dapat
menerbitkan pernyataan hukum keliru sebagai `grounded_answer`:

  A1  "40 bulan upah" dan "UU Nomor 999 Tahun 2099" terbit tanpa peringatan
  A2  kutipan ayat SAH ditolak pada 28/33 chunk karena `paragraph` tidak dipakai
  A3  halusinasi yang SUDAH terdeteksi tetap terbit bila ada 1 kalimat lain yang sah
  A4  endpoint draf menerima sitasi karangan lalu mencapnya "diteruskan dari backend"

Batas yang TIDAK ditutup (jangan diklaim): lihat docstring `app/verify.py` bagian A1.
Pemetaan baris tabel ("3 tahun -> 8 bulan upah") dan negasi terbalik LOLOS.
"""

from __future__ import annotations

import json
import sys
import threading
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db  # noqa: E402
from app.rag import generate_grounded_answer  # noqa: E402
from app.verify import (expand_paragraph_refs, extract_number_units,  # noqa: E402
                        extract_regulation_ids)
from scripts.seed_corpus import seed  # noqa: E402

GROUNDED = ("grounded_answer", "grounded_answer_partial")
PESANGON_Q = "Berapa pesangon saya? Saya bekerja 3 tahun PKWTT dan di-PHK."
PASAL_40 = "pp35-2021-pasal-40"


def _answer(db_path: str, text: str, query: str = PESANGON_Q, chunk: str = PASAL_40) -> dict:
    return generate_grounded_answer(
        query, db_path=db_path, llm_fn=lambda _: f"{text}\n[CITED_CHUNKS: {chunk}]")


def a1_angka(db_path: str) -> None:
    """A1 kriteria 1 & 2: angka salah ditolak, angka benar lolos."""
    cases = {
        "4": "grounded",     # 4 bulan upah memang ada di tabel pasal 40
        "40": "rejected",
        "200": "rejected",
        "999": "rejected",
    }
    for number, expected in cases.items():
        r = _answer(db_path, f"Uang pesangon untuk masa kerja 3 tahun dibayarkan sebesar "
                             f"{number} bulan upah.")
        if expected == "grounded":
            assert r["answer_kind"] in GROUNDED, (number, r["answer_kind"])
        else:
            assert r["answer_kind"] == "ungrounded_generation", (number, r["answer_kind"])
            assert r["citations"] == [], (number, r["citations"])
    print("A1.1) '40/200/999 bulan upah' ditolak; '4 bulan upah' tetap terbit")

    # Kriteria 6: batas yang diketahui -- pemetaan baris tabel TIDAK tertangkap.
    # "8 bulan" ada di tabel (masa kerja 7-8 tahun) sehingga lolos verifikasi
    # pasangan meski untuk 3 tahun itu salah. Dicatat, TIDAK di-assert sebagai bug
    # agar tidak terbaca sebagai kelulusan (mengikuti preseden butir j) test_step2).
    known_gap = _answer(db_path, "Uang pesangon untuk masa kerja 3 tahun dibayarkan sebesar 8 bulan upah.")
    print(f"A1.2) BATAS DIKETAHUI: '8 bulan' (salah untuk 3 tahun) -> {known_gap['answer_kind']} "
          f"[tidak di-assert; menutup ini butuh F2]")


def a1_peraturan(db_path: str) -> None:
    """A1 kriteria 3 & 4: peraturan fiktif ditolak, peraturan sah lolos."""
    fake = _answer(db_path, "Berdasarkan UU Nomor 999 Tahun 2099 Pasal 40, "
                            "pesangon untuk 3 tahun sebesar 4 bulan upah.")
    assert fake["answer_kind"] == "ungrounded_generation", fake["answer_kind"]
    assert "999" in fake.get("rejected_reason", ""), fake.get("rejected_reason")
    print("A1.3) UU Nomor 999 Tahun 2099 ditolak")

    ok = _answer(db_path, "Berdasarkan PP Nomor 35 Tahun 2021 Pasal 40, "
                          "pesangon untuk 3 tahun sebesar 4 bulan upah.")
    assert ok["answer_kind"] in GROUNDED, ok["answer_kind"]
    print("A1.4) PP Nomor 35 Tahun 2021 (disitasi sah) tetap terbit")

    # Regresi: nomor peraturan tidak boleh terbaca sebagai durasi.
    assert extract_number_units("PP Nomor 35 Tahun 2021") == set(), extract_number_units("PP Nomor 35 Tahun 2021")
    assert extract_number_units("Putusan Mahkamah Konstitusi Nomor 21 Tahun 2017") == set()
    assert ("3", "tahun") in extract_number_units("masa kerja 3 tahun")
    assert extract_regulation_ids("UU Nomor 6 Tahun 2023") == {("uu", "6", "2023")}
    print("A1.5) nomor peraturan tidak lagi dibaca sebagai durasi; durasi asli tetap diperiksa")


def a2_ayat(db_path: str) -> None:
    """A2: ayat sah diterima, ayat fiktif tetap ditolak."""
    query = "Berapa pesangon saya? 3 tahun PKWTT."
    for ayat in ("2", "5"):
        r = _answer(db_path, f"Berdasarkan Pasal 40 ayat ({ayat}), pesangon 3 tahun 4 bulan upah.", query)
        assert r["answer_kind"] in GROUNDED, (ayat, r["answer_kind"], r.get("rejected_reason"))
    print("A2.1) ayat (2) dan ayat (5) dari rentang 'ayat (1)-(5)' diterima")

    fake = _answer(db_path, "Berdasarkan Pasal 40 ayat (99), pesangon 3 tahun 4 bulan upah.", query)
    assert fake["answer_kind"] == "insufficient_evidence", fake["answer_kind"]
    assert "Ayat (99)" in fake.get("rejected_reason", ""), fake.get("rejected_reason")
    print("A2.2) ayat (99) fiktif tetap ditolak")

    # Regresi P2.2: pasal fiktif tetap ditolak.
    pasal = _answer(db_path, "Berdasarkan Pasal 999 ayat (7), pesangon 3 tahun 4 bulan upah.", query)
    assert pasal["answer_kind"] == "insufficient_evidence", pasal["answer_kind"]
    print("A2.3) Pasal 999 tetap ditolak (regresi P2.2)")

    assert expand_paragraph_refs("ayat (1)-(5)") == {"1", "2", "3", "4", "5"}
    assert expand_paragraph_refs("ayat (1) dan (2)") == {"1", "2"}
    print("A2.4) rentang ayat diekspansi dengan benar")


def a3_gerbang_klaim(db_path: str) -> None:
    """A3: klaim palsu dibuang per kalimat; seluruhnya palsu -> ungrounded."""
    mixed = (
        "Ringkasan Masalah: Pengusaha wajib membayar uang pesangon dan uang penghargaan masa kerja.\n"
        "Dasar Hukum Resmi: Berdasarkan putusan pengadilan pajak internasional, buruh wajib "
        "membayar penalti Rp500 juta.\n"
        "Langkah Konkret: Segera transfer deposit ke rekening pribadi direktur utama.\n"
    )
    r = _answer(db_path, mixed)
    message = r["assistant_message"].lower()
    assert "transfer deposit" not in message, r["assistant_message"]
    assert "500 juta" not in message, r["assistant_message"]
    assert "pesangon" in message, r["assistant_message"]
    assert r["answer_kind"] == "grounded_answer_partial", r["answer_kind"]
    assert len(r.get("removed_claims", [])) == 2, r.get("removed_claims")
    print(f"A3.1) 1 klaim sah + 2 halusinasi -> {r['answer_kind']}, 2 klaim dibuang, "
          f"kalimat palsu TIDAK terbit")

    all_fake = _answer(db_path, "Ikan tuna berenang di laut dalam. "
                                "Kue cokelat dipanggang tiga puluh menit.")
    assert all_fake["answer_kind"] == "ungrounded_generation", all_fake["answer_kind"]
    assert "belum menemukan dasar hukum" not in all_fake["assistant_message"].lower()
    print("A3.2) seluruh klaim palsu -> ungrounded_generation dengan pesan yang berbeda")

    # Jawaban pendek tanpa klaim hukum tidak boleh berubah nasibnya.
    thin = _answer(db_path, "Dasar hukum tersedia.")
    assert thin["answer_kind"] in GROUNDED, thin["answer_kind"]
    print("A3.3) jawaban tanpa klaim substantif tetap terbit (tidak over-reject)")


def a4_rekonsiliasi_draf(db_path: str) -> None:
    """A4: sitasi draf wajib cocok dengan korpus."""
    import app.server as server

    server.DB_PATH = db_path
    srv = server.make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def draft(citations: list) -> dict:
        body = json.dumps({
            "kind": "bipartit",
            "facts": {"pekerja": "A", "pemberi_kerja": "B", "pokok_masalah": "x",
                      "kronologi": "y", "permintaan": "z"},
            "citations": citations, "consent": True}).encode()
        req = urllib.request.Request(f"{base}/api/v1/documents/draft", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read())

    try:
        conn = get_db(db_path)
        real = conn.execute("SELECT content FROM legal_chunks WHERE id = ?", (PASAL_40,)).fetchone()[0]
        conn.close()

        forged = draft([{"chunk_id": "PALSU-999", "content": "99 bulan upah",
                         "document_title": "UU Karangan", "article": "Pasal 999",
                         "version": "v", "provenance": "x",
                         "official_url": "https://evil.example", "verified_in_corpus": True}])
        assert forged["legal_status"] != "grounded", forged["legal_status"]
        assert forged["legal_basis"] == [], forged["legal_basis"]
        assert "PALSU-999" in forged.get("rejected_citation_ids", []), forged
        print("A4.1) chunk_id karangan ditolak; legal_basis kosong")

        tampered = draft([{"chunk_id": PASAL_40, "content": real[:-1] + "X",
                           "verified_in_corpus": True}])
        assert tampered["legal_status"] != "grounded", tampered["legal_status"]
        assert tampered["legal_basis"] == [], tampered["legal_basis"]
        print("A4.2) ID sah dengan kutipan diubah 1 karakter ditolak")

        genuine = draft([{"chunk_id": PASAL_40, "content": real, "verified_in_corpus": True}])
        assert genuine["legal_status"] == "grounded", genuine["legal_status"]
        assert len(genuine["legal_basis"]) == 1, genuine["legal_basis"]
        print("A4.3) sitasi sah tetap menghasilkan legal_basis (FR-004 tidak dimatikan)")

        flagged = draft([{"chunk_id": "NGAWUR-1", "content": "apa saja",
                          "verified_in_corpus": True}])
        assert flagged["legal_basis"] == [], flagged["legal_basis"]
        print("A4.4) verified_in_corpus kiriman klien diabaikan")
    finally:
        srv.shutdown()


def main() -> None:
    with TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "step8.db")
        seed(db_path)
        a1_angka(db_path)
        a1_peraturan(db_path)
        a2_ayat(db_path)
        a3_gerbang_klaim(db_path)
        a4_rekonsiliasi_draf(db_path)
    print("STEP 8 (TAHAP 1: A1-A4) VERIFICATION: PASS")


if __name__ == "__main__":
    main()
