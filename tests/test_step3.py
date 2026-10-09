"""Step 3 verification: RAG engine + citation reconciliation. Stdlib only.

Usage: python3 tests/test_step3.py  (exit code 0 on success)
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.rag import generate_grounded_answer  # noqa: E402

DB = str(ROOT / "data" / "teman_kerja.db")


def main() -> None:
    def _boom(prompt, model="x"):
        raise AssertionError("LLM must NOT be invoked on insufficient evidence")
    r = generate_grounded_answer("resep nasi goreng", db_path=DB, llm_fn=_boom)
    assert r["answer_kind"] == "insufficient_evidence", r
    assert r["citations"] == [], r
    assert "serikat pekerja atau LBH" in r["assistant_message"], r
    assert r["needs_clarification"] is False
    print("1) out-of-scope fallback ok")

    fake = ("Ringkasan Masalah: PHK.\nDasar Hukum Resmi: Pasal 40.\n"
            "Langkah Konkret: cek surat.\n[CITED_CHUNKS: pp35-2021-pasal-40, fake-pasal-999]")
    r = generate_grounded_answer("Saya di-PHK masa kerja 3 tahun apakah dapat pesangon?",
                                 db_path=DB, llm_fn=lambda p: fake)
    ids = [c["chunk_id"] for c in r["citations"]]
    assert "fake-pasal-999" not in ids, ids
    assert "pp35-2021-pasal-40" in ids, ids
    assert all(c["verified_in_corpus"] is True for c in r["citations"]), r
    assert "[CITED_CHUNKS" not in r["assistant_message"], r
    assert r["answer_kind"] == "grounded_answer"
    print("2) citation tampering rejected ->", ids)

    r = generate_grounded_answer("Saya di-PHK masa kerja 3 tahun apakah dapat pesangon?",
                                 db_path=DB)
    assert r["answer_kind"] == "grounded_answer", r["answer_kind"]
    ids = [c["chunk_id"] for c in r["citations"]]
    assert "pp35-2021-pasal-40" in ids, ids
    assert len(r["assistant_message"]) > 50, "empty explanation"
    print("3) live e2e ok ->", ids)
    print("STEP 3 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
