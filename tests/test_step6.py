"""Step 6 verification: multi-turn RAG and citation safety. Stdlib only.

Usage: python3 tests/test_step6.py  (exit code 0 on success)
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.rag import generate_grounded_answer  # noqa: E402

DB = str(ROOT / "data" / "teman_kerja.db")


def main() -> None:
    history = [
        {"role": "user", "content": "Kontrak PKWT saya habis dan belum menerima uang kompensasi."},
        {"role": "assistant", "content": "Saya akan memeriksa ketentuan kompensasi PKWT."},
    ]
    prompts = []

    def followup_llm(prompt):
        prompts.append(prompt)
        return "Ringkasan Masalah: lanjut.\n[CITED_CHUNKS: pp35-2021-pasal-15]"

    r = generate_grounded_answer("berapa hitungannya?", history=history, db_path=DB,
                                 llm_fn=followup_llm)
    assert r["answer_kind"] == "grounded_answer", r
    assert r["citations"][0]["chunk_id"] == "pp35-2021-pasal-15", r
    assert "RINGKASAN RIWAYAT" in prompts[0] and history[0]["content"] in prompts[0], prompts[0]
    print("1) multi-turn follow-up retrieval and prompt context ok")

    r = generate_grounded_answer(
        "Saya di-PHK, apa hak saya?", db_path=DB,
        llm_fn=lambda _: "Ringkasan.\n[CITED_CHUNKS: chunk-palsu]")
    assert r["answer_kind"] == "insufficient_evidence" and r["citations"] == [], r
    print("2) missing/invalid citation rejected without top-1 fallback")

    r = generate_grounded_answer(
        "Saya PKWTT di-PHK masa kerja 3 tahun, apakah dapat pesangon?", db_path=DB,
        llm_fn=lambda _: "Jawaban.\n[CITED_CHUNKS: pp35-2021-pasal-40]")
    assert r["citations"] and r["citations"][0]["content"], r
    assert r["needs_clarification"] is False, r
    print("3) verified citation includes content")

    r = generate_grounded_answer(
        "Apa hak pesangon saya?", db_path=DB,
        llm_fn=lambda _: "Jawaban.\n[CITED_CHUNKS: pp35-2021-pasal-40]")
    assert r["needs_clarification"] is True, r
    print("4) missing tenure/status requests clarification")
    print("STEP 6 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
