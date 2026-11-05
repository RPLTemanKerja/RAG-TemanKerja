"""Step 6 verification: multi-turn RAG and citation safety. Stdlib only.

Usage: python3 tests/test_step6.py  (exit code 0 on success)

Memakai database sementara + seed deterministik, sehingga tes tidak bergantung
pada data/teman_kerja.db (gitignored) dan tetap lulus pada fresh clone.
"""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import seed_corpus  # noqa: E402
from app.rag import generate_grounded_answer  # noqa: E402


def run(db_path: str) -> None:
    history = [
        {"role": "user", "content": "Kontrak PKWT saya habis dan belum menerima uang kompensasi."},
        {"role": "assistant", "content": "Saya akan memeriksa ketentuan kompensasi PKWT."},
    ]
    prompts = []

    def followup_llm(prompt):
        prompts.append(prompt)
        return "Ringkasan Masalah: lanjut.\n[CITED_CHUNKS: pp35-2021-pasal-15]"

    r = generate_grounded_answer("berapa hitungannya?", history=history, db_path=db_path,
                                 llm_fn=followup_llm)
    assert r["answer_kind"] == "grounded_answer", r
    assert r["citations"][0]["chunk_id"] == "pp35-2021-pasal-15", r
    assert "RINGKASAN RIWAYAT" in prompts[0] and history[0]["content"] in prompts[0], prompts[0]
    print("1) multi-turn follow-up retrieval and prompt context ok")

    r = generate_grounded_answer(
        "Saya di-PHK, apa hak saya?", db_path=db_path,
        llm_fn=lambda _: "Ringkasan.\n[CITED_CHUNKS: chunk-palsu]")
    assert r["answer_kind"] == "insufficient_evidence" and r["citations"] == [], r
    print("2) missing/invalid citation rejected without top-1 fallback")

    r = generate_grounded_answer(
        "Saya PKWTT di-PHK masa kerja 3 tahun, apakah dapat pesangon?", db_path=db_path,
        llm_fn=lambda _: "Jawaban.\n[CITED_CHUNKS: pp35-2021-pasal-40]")
    assert r["citations"] and r["citations"][0]["content"], r
    assert r["needs_clarification"] is False, r
    print("3) verified citation includes content")

    r = generate_grounded_answer(
        "Apa hak pesangon saya?", db_path=db_path,
        llm_fn=lambda _: "Jawaban.\n[CITED_CHUNKS: pp35-2021-pasal-40]")
    assert r["needs_clarification"] is True, r
    print("4) missing tenure/status requests clarification")

    # P0.4: kegagalan provider TIDAK boleh menyamar sebagai "pasal tidak ditemukan".
    down = json.dumps({"status": "provider_unavailable", "assistant_message": "x"})
    r = generate_grounded_answer("uang kompensasi PKWT saya belum dibayar",
                                 db_path=db_path, llm_fn=lambda _: down)
    assert r["answer_kind"] == "service_unavailable", r
    assert r["answer_kind"] != "insufficient_evidence", r
    assert r["citations"] == [] and r["needs_clarification"] is False, r
    assert "tidak dapat dihubungi" in r["assistant_message"], r
    assert "belum menemukan dasar hukum" not in r["assistant_message"], r
    print("5) provider outage reported as service_unavailable, not missing law")

    # Kontrol: korpus benar-benar tidak punya jawabannya -> tetap insufficient_evidence.
    r = generate_grounded_answer("resep nasi goreng", db_path=db_path,
                                 llm_fn=lambda _: "tidak terpanggil")
    assert r["answer_kind"] == "insufficient_evidence", r
    print("6) genuine no-evidence case still insufficient_evidence")

    # P2.1 -- klaim yang tidak bersandar pada bukti harus ditolak, meskipun
    # chunk_id yang disitasi SAH. Sebelumnya rekonsiliasi ID saja sudah cukup
    # untuk menerbitkan jawaban "grounded".
    #
    # A1 (2026-11-05): kasus ini kini tertangkap LEBIH AWAL oleh verifikasi
    # identitas peraturan -- "Putusan Mahkamah Konstitusi Nomor 21 Tahun 2017"
    # tidak ada di sitasi, sehingga ditolak sebagai peraturan fiktif dengan
    # `answer_kind = "ungrounded_generation"` (bukan lagi `insufficient_evidence`,
    # karena yang gagal adalah teks jawaban, bukan ketersediaan hukumnya).
    r = generate_grounded_answer(
        "uang kompensasi PKWT saya belum dibayar", db_path=db_path,
        llm_fn=lambda _: ("Ringkasan Masalah: Putusan Mahkamah Konstitusi Nomor 21 Tahun 2017 "
                          "membatalkan seluruh ketentuan kompensasi.\n"
                          "[CITED_CHUNKS: pp35-2021-pasal-15]"))
    assert r["answer_kind"] == "ungrounded_generation", r
    assert r["citations"] == [], r
    assert r.get("rejected_reason"), r
    print("7) klaim tanpa dukungan bukti ditolak meski chunk_id sah")

    # P2.2 -- nomor pasal/ayat di NARASI yang tidak ada di bukti harus ditolak.
    # Rekonsiliasi lama hanya membersihkan citations[], narasi dikirim utuh.
    r = generate_grounded_answer(
        "uang kompensasi PKWT saya belum dibayar", db_path=db_path,
        llm_fn=lambda _: ("Ringkasan Masalah: Berdasarkan Pasal 999 ayat (7), kompensasi "
                          "wajib dibayar dua kali lipat.\n[CITED_CHUNKS: pp35-2021-pasal-15]"))
    assert r["answer_kind"] == "insufficient_evidence", r
    assert "Pasal 999" in r.get("rejected_reason", ""), r
    print("8) nomor pasal fiktif di narasi ditolak")

    # ...tetapi jawaban yang benar-benar bersandar pada bukti harus TETAP lolos.
    r = generate_grounded_answer(
        "uang kompensasi PKWT saya belum dibayar", db_path=db_path,
        llm_fn=lambda _: ("Ringkasan Masalah: Pasal 15 mengatur hak kompensasi bagi pekerja "
                          "PKWT yang berakhir masa kerjanya.\n[CITED_CHUNKS: pp35-2021-pasal-15]"))
    assert r["answer_kind"] == "grounded_answer", r
    assert r["citations"][0]["chunk_id"] == "pp35-2021-pasal-15", r
    print("9) jawaban yang bersandar pada bukti tetap grounded_answer")

    # FR-009: format keluaran dapat dipilih. Prompt harus meminta bagian yang
    # sesuai, dan format tak dikenal harus JATUH ke default (bukan crash).
    import re as _re

    def _capture(prompt):
        match = _re.search(r"format bagian: ([^.\n]+)", prompt)
        _capture.sections = match.group(1) if match else ""
        return ("Ringkasan Masalah: Pasal 15 mengatur hak kompensasi bagi pekerja PKWT "
                "yang berakhir masa kerjanya.\n[CITED_CHUNKS: pp35-2021-pasal-15]")

    r = generate_grounded_answer("uang kompensasi PKWT saya belum dibayar", db_path=db_path,
                                 llm_fn=_capture, response_format="ringkasan")
    assert r["answer_kind"] == "grounded_answer", r
    assert r["response_format"] == "ringkasan", r
    assert "Langkah Konkret" not in _capture.sections, _capture.sections

    r = generate_grounded_answer("uang kompensasi PKWT saya belum dibayar", db_path=db_path,
                                 llm_fn=_capture, response_format="panduan")
    assert "Langkah Konkret" in _capture.sections, _capture.sections

    r = generate_grounded_answer("uang kompensasi PKWT saya belum dibayar", db_path=db_path,
                                 llm_fn=_capture, response_format="tidak-dikenal")
    assert r["response_format"] == "panduan", r
    print("10) FR-009 format ringkasan/panduan dipilih, format asing jatuh ke default")


def main() -> None:
    with TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "step6.db")
        assert seed_corpus.seed(db_path) == (3, 33), "fingerprint seed tidak cocok"
        run(db_path)
    print("STEP 6 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
