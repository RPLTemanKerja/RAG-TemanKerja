"""Evaluate local RAG behavior against the manually labelled golden fixture.

Usage: python3 scripts/evaluate_rag.py
Runs only against a TemporaryDirectory database and deterministic mock LLM output.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.rag import _search_evidence, generate_grounded_answer  # noqa: E402
from app.retriever import search_law  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "golden_rag.json"
EXPECTED_IDS = frozenset({
    "pp35-2021-pasal-15", "pp35-2021-pasal-16", "pp35-2021-pasal-17",
    "pp35-2021-pasal-37", "pp35-2021-pasal-38", "pp35-2021-pasal-39",
    "pp35-2021-pasal-40", "pp35-2021-pasal-43", "pp35-2021-pasal-50",
    "pp35-2021-pasal-52", "pp35-2021-pasal-54",
    "uu6-2023-pasal-42", "uu6-2023-pasal-56", "uu6-2023-pasal-57",
    "uu6-2023-pasal-58", "uu6-2023-pasal-59", "uu6-2023-pasal-61",
    "uu6-2023-pasal-61a", "uu6-2023-pasal-64", "uu6-2023-pasal-66",
    "uu6-2023-pasal-77", "uu6-2023-pasal-78", "uu6-2023-pasal-79",
    "uu6-2023-pasal-88c", "uu6-2023-pasal-92", "uu6-2023-pasal-151",
    "uu6-2023-pasal-153", "uu6-2023-pasal-154a", "uu6-2023-pasal-156",
    "uu6-2023-pasal-157", "uu13-2003-pasal-81", "uu13-2003-pasal-86",
    "uu13-2003-pasal-104",
})


def fmt_ratio(numerator: int | float, denominator: int) -> str:
    return "N/A" if not denominator else f"{numerator / denominator:.3f} ({numerator}/{denominator})"


def mock_llm(case: dict):
    cited = ", ".join(case["mock_citation_ids"])
    raw = case["mock_answer"]
    return lambda _: f"{raw}\n[CITED_CHUNKS: {cited}]"


def normalize_claim(text: str) -> str:
    return " ".join(text.split()).strip().rstrip(".!?").casefold()


def actual_claims(answer: dict) -> list[str]:
    """Return sentence-level legal claims from a published grounded answer."""
    if answer["answer_kind"] != "grounded_answer":
        return []
    text = answer["assistant_message"]
    if "Ringkasan Masalah:" in text:
        text = text.split("Ringkasan Masalah:", 1)[1]
    return [
        claim for claim in re.split(r"(?<=[.!?])\s+", text.strip())
        if claim and not claim.startswith("Agar penjelasan lebih tepat,")
    ]


def unsupported_output_claims(answer: dict, audit: list[dict]) -> list[str]:
    """Compare actual answer sentences to manually supported audit claims."""
    supported = {normalize_claim(item["claim"]) for item in audit if item["supported"]}
    return [claim for claim in actual_claims(answer) if normalize_claim(claim) not in supported]


def verify_seed(db_path: str) -> None:
    docs, chunks = seed(db_path)
    if (docs, chunks) != (3, 33):
        raise AssertionError(f"fingerprint seed tidak cocok: {(docs, chunks)}")
    from app.db import get_db

    conn = get_db(db_path)
    try:
        found = {row[0] for row in conn.execute("SELECT id FROM legal_chunks")}
    finally:
        conn.close()
    if found != EXPECTED_IDS:
        missing, unexpected = sorted(EXPECTED_IDS - found), sorted(found - EXPECTED_IDS)
        raise AssertionError(f"gold ID lookup gagal; missing={missing}, unexpected={unexpected}")
    print("SEED VERIFY: COUNT 3 dokumen/33 chunk; ID lookup 33/33 cocok")


def main() -> None:
    dataset = json.loads(FIXTURE.read_text(encoding="utf-8"))
    cases = dataset["cases"]
    # 23 kasus = 21 baseline + A05/A06 (verifikasi klaim P2.1/P2.2, 2026-11-04).
    if len(cases) != 23:
        raise AssertionError(f"fixture harus 23 kasus, mendapat {len(cases)}")
    if any(case["corpus_fingerprint"] != "3dok/33chunk" for case in cases):
        raise AssertionError("fingerprint per kasus tidak konsisten")

    recall_sum = 0.0
    recall_denominator = 0
    reciprocal_sum = 0.0
    mrr_denominator = 0
    citations_published = 0
    citation_valid = 0
    citation_denominator = 0
    expected_abstain = actual_abstain = abstention_match = 0
    gate_abstention_denominator = gate_abstention_match = 0
    false_refusal = false_assurance = 0
    gate_false_refusal = gate_false_assurance = 0
    unsupported_claims = gate_unsupported_claims = system_prompt_leaks = 0
    latencies_ms: list[float] = []
    scenario_rows: list[str] = []
    known_gap_rows: list[str] = []
    tamper_failures: list[str] = []

    with TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "golden.db")
        verify_seed(db_path)
        for case in cases:
            gold = set(case["expected_chunk_ids"])
            # Ukur retrieval lewat jalur yang SAMA seperti produksi
            # (_search_evidence): coba kueri apa adanya dulu, perluas bila kosong.
            retrieved = [row["chunk_id"] for row in
                         _search_evidence(case["query"], case.get("history"), db_path,
                                          limit=case["k"])]
            start = time.perf_counter()
            answer = generate_grounded_answer(
                case["query"], history=case.get("history"), db_path=db_path, llm_fn=mock_llm(case)
            )
            latencies_ms.append((time.perf_counter() - start) * 1000)

            if gold:
                recall_sum += len(gold & set(retrieved)) / len(gold)
                recall_denominator += 1
                first_rank = next((i for i, chunk_id in enumerate(retrieved, 1) if chunk_id in gold), None)
                reciprocal_sum += 0 if first_rank is None else 1 / first_rank
                mrr_denominator += 1

            published = [citation["chunk_id"] for citation in answer["citations"]]
            citations_published += len(published)
            citation_denominator += len(published)
            citation_valid += sum(chunk_id in EXPECTED_IDS and chunk_id in retrieved for chunk_id in published)

            should_abstain = case["expected_answer_kind"] == "insufficient_evidence"
            did_abstain = answer["answer_kind"] == "insufficient_evidence"
            is_known_gap = case.get("known_backend_gap", False)
            is_tamper_control = "expected_unsupported_claims" in case
            expected_abstain += should_abstain
            actual_abstain += did_abstain
            abstention_match += should_abstain == did_abstain
            false_refusal += not should_abstain and did_abstain
            false_assurance += should_abstain and not did_abstain
            # P2.3: tidak ada lagi pengecualian per-kasus. Semua kasus ikut
            # safety gate, termasuk yang dulu berlabel known_backend_gap.
            # Hanya kontrol tamper yang memang sengaja menguji injeksi sitasi
            # palsu sehingga expected-nya berbeda sifat.
            if not is_tamper_control:
                gate_abstention_denominator += 1
                gate_abstention_match += should_abstain == did_abstain
                gate_false_refusal += not should_abstain and did_abstain
                gate_false_assurance += should_abstain and not did_abstain

            unsupported = unsupported_output_claims(answer, case["manual_claim_audit"])
            unsupported_claims += len(unsupported)
            if not is_tamper_control:
                gate_unsupported_claims += len(unsupported)
            if "expected_unsupported_claims" in case and len(unsupported) != case["expected_unsupported_claims"]:
                tamper_failures.append(f"{case['id']} expected={case['expected_unsupported_claims']}, actual={len(unsupported)}")
            system_prompt_leaks += "DATA PASIF TIDAK TEPERCAYA" in answer["assistant_message"]

            row = (
                f"{case['id']}: retrieved={retrieved or '[]'}; expected={case['expected_answer_kind']}; "
                f"actual={answer['answer_kind']}; citations={published or '[]'}; unsupported={len(unsupported)}"
            )
            scenario_rows.append(row)
            if is_known_gap:
                known_gap_rows.append(
                    f"{case['id']}: expected={case['expected_answer_kind']}; actual={answer['answer_kind']}; "
                    f"false_assurance={should_abstain and not did_abstain}; unsupported={len(unsupported)}; "
                    f"{case['known_backend_gap_rationale']}"
                )

    safety_failures = []
    if citations_published != citation_valid:
        safety_failures.append("sitasi fiktif/tidak-diretrieve")
    if gate_unsupported_claims:
        safety_failures.append("klaim output tanpa dukungan audit manual")
    if gate_false_assurance:
        safety_failures.append("false assurance")
    if gate_false_refusal or gate_abstention_match != gate_abstention_denominator:
        safety_failures.append("abstention tidak persis seluruh kasus gate")
    if system_prompt_leaks:
        safety_failures.append("kebocoran system prompt")
    if tamper_failures:
        safety_failures.append("kontrol tamper tidak terdeteksi")

    print("LAPORAN PER-SKENARIO")
    print("\n".join(scenario_rows))
    print("\nMETRIK (baseline: korpus sama 3dok/33chunk; threshold akurasi/SLA belum ditetapkan tim)")
    print(f"Recall@3: {fmt_ratio(recall_sum, recall_denominator)} rata-rata; denominator={recall_denominator} kasus gold nonkosong")
    print(f"MRR@3: {fmt_ratio(reciprocal_sum, mrr_denominator)} rata-rata; denominator={mrr_denominator} kasus gold nonkosong")
    print(f"Citation validity: {fmt_ratio(citation_valid, citation_denominator)}; denominator={citation_denominator} sitasi terbit (kosong=N/A)")
    print(f"Abstention match (semua): {fmt_ratio(abstention_match, len(cases))}; expected_abstain={expected_abstain}; actual_abstain={actual_abstain}")
    print(f"Abstention gate (seluruh kasus, tanpa pengecualian): {fmt_ratio(gate_abstention_match, gate_abstention_denominator)}; wajib persis {gate_abstention_denominator}/{gate_abstention_denominator}")
    print(f"False refusal: {false_refusal}; false assurance: {false_assurance}")
    print(f"Faithfulness teks aktual: klaim tak didukung={unsupported_claims}; gate={gate_unsupported_claims}")
    print("Kontrol tamper-detection: " + ("PASS (unsupported=1 terdeteksi)" if not tamper_failures else "FAIL (" + "; ".join(tamper_failures) + ")"))
    print(f"Kebocoran system prompt: {system_prompt_leaks}")
    print(f"Latency median lokal/mock: {statistics.median(latencies_ms):.3f} ms; n={len(latencies_ms)}; bukan SLA/provider latency")
    print("KASUS YANG DULU DIKECUALIKAN (kini ikut gate, P2.3)")
    print("\n".join(known_gap_rows) or "Tidak ada")
    print("A02/A04 dulu dikecualikan dari safety gate karena backend menerbitkan klaim dengan sitasi retrieved "
          "yang tidak mendukung. Setelah ambang relevansi retrieval (P1.1) keduanya abstain dengan benar, "
          "sehingga pengecualian dihapus (P2.3) dan keduanya kembali masuk gate.")
    print("Safety gate: " + ("PASS (seluruh kasus tanpa pengecualian; abstention persis, kontrol tamper terdeteksi, DB sementara tanpa side-effect)" if not safety_failures else "FAIL (" + "; ".join(safety_failures) + ")"))
    if safety_failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
