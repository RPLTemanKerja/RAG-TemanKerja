"""Step 3 verification: RAG engine + citation reconciliation. Stdlib only.

Usage: python3 tests/test_step3.py  (exit code 0 on success)
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import seed_corpus  # noqa: E402
from app.rag import _has_unsupported_specific_context, generate_grounded_answer  # noqa: E402

QUESTION = "Saya di-PHK masa kerja 3 tahun apakah dapat pesangon?"
PESANGON_IDS = {"pp35-2021-pasal-40", "uu6-2023-pasal-156"}


def main() -> None:
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "fixture.db")
        assert seed_corpus.seed(db) == (3, 33)

        def _boom(prompt, model="x"):
            raise AssertionError("LLM must NOT be invoked on insufficient evidence")

        r = generate_grounded_answer("resep nasi goreng", db_path=db, llm_fn=_boom)
        assert r["answer_kind"] == "insufficient_evidence", r
        assert r["citations"] == [], r
        assert "serikat pekerja atau LBH" in r["assistant_message"], r
        assert r["needs_clarification"] is False
        print("1) out-of-scope fallback ok")

        for question in ("APD helm proyek wajib disediakan?", "Berapa lama cuti melahirkan?"):
            r = generate_grounded_answer(question, db_path=db, llm_fn=_boom)
            assert r["answer_kind"] == "insufficient_evidence", r
            assert r["citations"] == [], r
        print("1b) APD/cuti melahirkan fallback tanpa sitasi ok")

        helmet_mock = lambda _: "Dasar hukum mock.\n[CITED_CHUNKS: uu13-2003-pasal-86]"
        r = generate_grounded_answer(
            "Perusahaan wajib menyediakan helm untuk keselamatan dan kesehatan kerja?",
            db_path=db, llm_fn=helmet_mock)
        assert r["answer_kind"] == "insufficient_evidence" and r["citations"] == [], r
        assert not _has_unsupported_specific_context("Apakah helm wajib menurut rambu lalu lintas?", None)
        history = [{"role": "user", "content": "APD helm proyek wajib disediakan?"}]
        r = generate_grounded_answer("Apa hak saya?", history=history, db_path=db, llm_fn=helmet_mock)
        assert r["answer_kind"] == "insufficient_evidence" and r["citations"] == [], r
        r = generate_grounded_answer(
            "Apa dasar hukum cuti haid?", history=history, db_path=db,
            llm_fn=lambda _: "Dasar hukum tersedia.\n[CITED_CHUNKS: uu13-2003-pasal-81]")
        assert r["answer_kind"] == "grounded_answer", r
        assert [c["chunk_id"] for c in r["citations"]] == ["uu13-2003-pasal-81"], r
        print("1c) helm K3/history APD abstain; topik baru jelas tetap normal")

        def _grounded(prompt, model="x"):
            # B5 (2026-11-05): konteks kini dibungkus <korpus id="..."> agar isi
            # chunk tidak dapat "keluar" dari blok data. Penanda lama "[ID: ...]"
            # diganti atribut id, jadi tes ini memeriksa bentuk yang baru.
            assert all(f'id="{chunk_id}"' in prompt for chunk_id in PESANGON_IDS), prompt
            assert prompt.count("</korpus>") == prompt.count("<korpus "), prompt
            # Klaim harus BENAR-BENAR bersandar pada chunk yang disitasi.
            # Sebelumnya mock menulis "Dua sumber pesangon tersedia." yang tidak
            # dinyatakan di pasal mana pun (support 0.25). Setelah verifikasi
            # diperketat (2026-11-05) kalimat itu menjadi satu-satunya klaim
            # substantif sehingga seluruh jawaban ditolak -- perilaku yang benar,
            # tetapi membuat tes ini menguji hal yang salah. Mock kini memakai
            # kalimat dari isi pasal, seperti jawaban yang seharusnya.
            return ("Ringkasan Masalah: Pengusaha wajib membayar uang pesangon dan "
                    "uang penghargaan masa kerja kepada pekerja yang di-PHK.\n"
                    "Dasar Hukum Resmi: Uang pesangon dihitung berdasarkan masa kerja.\n"
                    "Langkah Konkret: Uang pesangon dibayarkan sebesar 4 bulan upah.\n"
                    "[CITED_CHUNKS: pp35-2021-pasal-40, uu6-2023-pasal-156]")

        r = generate_grounded_answer(QUESTION, db_path=db, llm_fn=_grounded)
        ids = [c["chunk_id"] for c in r["citations"]]
        # Tes ini menguji: sitasi lengkap, tag terpotong, dan jawaban bersandar
        # benar-benar TERBIT. Klaim dibuang tidak diharapkan lagi karena mock
        # memakai kalimat yang bersandar pada pasal.
        assert r["answer_kind"] in ("grounded_answer", "grounded_answer_partial"), r
        if r.get("removed_claims"):
            raise AssertionError(f"klaim bersandar seharusnya tidak dibuang: {r['removed_claims']}")
            assert "Dua sumber pesangon tersedia" not in r["assistant_message"], r
        assert PESANGON_IDS <= set(ids), ids
        assert all(c["verified_in_corpus"] is True for c in r["citations"]), r
        assert "[CITED_CHUNKS" not in r["assistant_message"], r
        print("2) deterministic e2e ->", ids)

        fake = ("Ringkasan Masalah: PHK.\nDasar Hukum Resmi: Pasal 40.\n"
                "Langkah Konkret: cek surat.\n[CITED_CHUNKS: pp35-2021-pasal-40, fake-pasal-999]")
        r = generate_grounded_answer(QUESTION, db_path=db, llm_fn=lambda p: fake)
        ids = [c["chunk_id"] for c in r["citations"]]
        assert "fake-pasal-999" not in ids, ids
        assert "pp35-2021-pasal-40" in ids, ids
        assert all(c["verified_in_corpus"] is True for c in r["citations"]), r
        assert "[CITED_CHUNKS" not in r["assistant_message"], r
        assert r["answer_kind"] == "grounded_answer"
        print("3) citation tampering rejected ->", ids)

        r = generate_grounded_answer(
            "Saya cuti haid karena sakit, apa dasar hukumnya?", db_path=db,
            llm_fn=lambda _: "Dasar hukum tersedia.\n[CITED_CHUNKS: uu13-2003-pasal-81]")
        assert r["answer_kind"] == "grounded_answer", r
        assert r["citations"][0]["content"] and r["citations"][0]["source_url"], r
        assert r["citations"][0]["verified_in_corpus"] is True, r
        print("3b) P2 citation carries content/source URL")

        r = generate_grounded_answer(
            "Saya ingin membentuk serikat pekerja, apa dasar hukumnya?", db_path=db,
            llm_fn=lambda _: "Dasar hukum tersedia.\n[CITED_CHUNKS: uu13-2003-pasal-104]")
        assert r["answer_kind"] == "grounded_answer", r
        citation = r["citations"][0]
        assert citation["source_url"] == "https://jdih.kemnaker.go.id/peraturan/detail/27/undang-undang-nomor-13-tahun-2003", citation
        assert "mengelola keuangan serta mempertanggungjawabkan keuangan organisasi" in citation["content"], citation
        print("3bb) P2 Pasal 104 citation memakai isi dan URL resmi yang dikoreksi")

        r = generate_grounded_answer(
            "Saya cuti haid karena sakit, apa dasar hukumnya?", db_path=db,
            llm_fn=lambda _: "Jawaban tanpa bukti.\n[CITED_CHUNKS: palsu-pasal-999]")
        assert r["answer_kind"] == "insufficient_evidence" and r["citations"] == [], r
        print("3c) fake-only citation -> fallback tanpa sitasi")

        # Provider outage adalah kegagalan layanan, BUKAN bukti bahwa dasar hukum tidak ada.
        # Sebelumnya tes ini mengunci perilaku bug: outage dilaporkan sebagai
        # insufficient_evidence sehingga pengguna diberi tahu pasalnya tidak tersedia
        # padahal yang gagal adalah gateway LLM.
        unavailable = lambda p: '{"status": "provider_unavailable"}'
        r = generate_grounded_answer(QUESTION, db_path=db, llm_fn=unavailable)
        assert r["answer_kind"] == "service_unavailable", r
        assert r["answer_kind"] != "insufficient_evidence", r
        assert r["citations"] == [], r
        assert "belum menemukan dasar hukum" not in r["assistant_message"], r
        print("4) unavailable provider -> service_unavailable (bukan insufficient_evidence)")

        # Timeout provider harus cukup untuk prompt RAG nyata. Diukur pada
        # provider sebenarnya: median 15.0s, maksimum 24.3s untuk prompt
        # ~4.2k karakter. Nilai lama 15s membuat ~43% permintaan gagal.
        import app.rag as _rag
        assert _rag.LLM_TIMEOUT_SECONDS >= 60, _rag.LLM_TIMEOUT_SECONDS

        # Satu retry: kegagalan sesekali provider tidak boleh langsung
        # dilaporkan sebagai layanan mati.
        attempts = {"n": 0}
        real_run = _rag.subprocess.run

        def flaky(cmd, **kwargs):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise _rag.subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 0))
            return real_run(["printf", '{"choices":[{"message":{"content":"PULIH"}}]}'],
                            capture_output=True, text=True, check=True)

        with patch("app.rag.subprocess.run", side_effect=flaky):
            out = _rag._call_9router("prompt")
        assert out == "PULIH", out
        assert attempts["n"] == 2, attempts
        print(f"4b) timeout={_rag.LLM_TIMEOUT_SECONDS}s dan retry memulihkan kegagalan sesekali")

        if os.getenv("LIVE_PROVIDER_SMOKE") == "1":
            r = generate_grounded_answer(QUESTION, db_path=db)
            print("5) live smoke ->", r["answer_kind"])
        else:
            print("5) live smoke SKIP (set LIVE_PROVIDER_SMOKE=1)")
    print("STEP 3 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
