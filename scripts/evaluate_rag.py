"""Evaluate local RAG behavior against manually labelled golden fixtures.

Usage:
    python3 scripts/evaluate_rag.py            # GATE: hanya holdout
    python3 scripts/evaluate_rag.py --dev      # laporan tambahan untuk dev set
    python3 scripts/evaluate_rag.py --all      # dev + holdout (bukan gate)

Menjalankan hanya terhadap database sementara dan mock LLM deterministik.

PENTING -- apa yang BENAR-BENAR diukur skrip ini
------------------------------------------------
Ini evaluator **kontrak**, bukan evaluator kualitas RAG. `mock_llm` mengembalikan
`case["mock_answer"]` yang ditulis analis, lalu dibandingkan dengan
`case["manual_claim_audit"]` yang umumnya verbatim sama dengan teks itu. Karena itu:

  - Metrik retrieval (Recall@k, MRR) mengukur kode dengan sungguh-sungguh.
  - Metrik "klaim tak didukung" TIDAK mengukur faithfulness LLM. Ia hanya
    membuktikan plumbing konsisten. Jangan sebut angka itu faithfulness.

Faithfulness dan answer relevance sejati hanya dapat diukur dengan provider LLM
nyata dan penilaian manusia -> scripts/evaluate_live_rag.py.

Split dev/holdout
-----------------
`golden_holdout.json` DIBEKUKAN: berisi `content_sha256`. Bila isinya berubah
tanpa hitung ulang hash, evaluator menolak berjalan. Gate hanya memakai holdout,
sehingga tuning pada dev tidak lagi menaikkan skor gate secara palsu.
"""

from __future__ import annotations

import hashlib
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
from scripts.seed_corpus import seed  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
DEV_FIXTURE = FIXTURES / "golden_dev.json"
HOLDOUT_FIXTURE = FIXTURES / "golden_holdout.json"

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

REQUIRED_CASE_FIELDS = ("query", "expected_chunk_ids", "expected_answer_kind",
                        "kategori", "mock_citation_ids", "mock_answer", "manual_claim_audit")


def fmt_ratio(numerator: int | float, denominator: int) -> str:
    return "N/A" if not denominator else f"{numerator / denominator:.3f} ({numerator}/{denominator})"


def mock_llm(case: dict):
    cited = ", ".join(case["mock_citation_ids"])
    raw = case["mock_answer"]
    return lambda _: f"{raw}\n[CITED_CHUNKS: {cited}]"


def normalize_claim(text: str) -> str:
    return " ".join(text.split()).strip().rstrip(".!?").casefold()


def actual_claims(answer: dict) -> list[str]:
    """Return sentence-level legal claims from a published answer."""
    if answer["answer_kind"] not in ("grounded_answer", "grounded_answer_partial"):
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


def load_fixture(path: Path, expect_split: str, expect_frozen: bool) -> dict:
    if not path.is_file():
        raise AssertionError(f"{path.name} tidak ditemukan")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("split") != expect_split:
        raise AssertionError(f"{path.name}: split harus '{expect_split}', "
                             f"mendapat {payload.get('split')!r}")
    if bool(payload.get("frozen")) != expect_frozen:
        raise AssertionError(f"{path.name}: frozen harus {expect_frozen}")
    cases = payload.get("cases") or []
    if not cases:
        raise AssertionError(f"{path.name}: tidak ada kasus")
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        raise AssertionError(f"{path.name}: id kasus duplikat")
    for case in cases:
        for field in REQUIRED_CASE_FIELDS:
            if field not in case:
                raise AssertionError(f"{path.name}: kasus {case['id']} kehilangan field {field}")
        if case["corpus_fingerprint"] != "3dok/33chunk":
            raise AssertionError(f"{path.name}: fingerprint {case['id']} tidak konsisten")
    return payload


def verify_holdout_frozen(payload: dict) -> None:
    """Holdout harus beku: isi berubah -> tolak, jangan diam-diam jadi skor baru."""
    expected = payload.get("content_sha256")
    if not expected:
        raise AssertionError("golden_holdout.json: content_sha256 hilang; holdout tidak terkunci")
    actual = hashlib.sha256(
        json.dumps(payload["cases"], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if actual != expected:
        raise AssertionError(
            "golden_holdout.json BERUBAH tanpa kenaikan revisi.\n"
            f"  tercatat: {expected}\n  sekarang: {actual}\n"
            "Holdout dipakai sebagai gate; mengubahnya saat tuning membatalkan gunanya.\n"
            "Bila perubahan memang disengaja: naikkan labeling_policy.dataset_revision, "
            "hitung ulang content_sha256, dan catat alasannya di commit message.")
    print(f"HOLDOUT FROZEN: sha256 {expected[:16]}... terverifikasi")


def run_cases(cases: list[dict], db_path: str) -> dict:
    """Jalankan seluruh kasus, kembalikan metrik mentah + baris laporan."""
    recall_sum = 0.0
    recall_den = 0
    mrr_sum = 0.0
    mrr_den = 0
    citations_published = citation_valid = citation_den = 0
    expected_abstain = actual_abstain = abstention_match = 0
    gate_abstention_den = gate_abstention_match = 0
    false_refusal = false_assurance = 0
    gate_false_refusal = gate_false_assurance = 0
    unsupported_claims = gate_unsupported_claims = system_prompt_leaks = 0
    latencies_ms: list[float] = []
    rows: list[str] = []
    tamper_failures: list[str] = []
    known_gap_rows: list[str] = []
    retrieval_leaks: list[str] = []
    kind_failures: list[str] = []

    for case in cases:
        gold = set(case["expected_chunk_ids"])
        retrieved = [row["chunk_id"] for row in
                     _search_evidence(case["query"], case.get("history"), db_path,
                                      limit=case["k"])]
        # Kasus yang SEHARUSNYA tidak punya dasar hukum di korpus: retrieval wajib
        # kosong. Tanpa pemeriksaan ini, kebocoran retrieval tersamarkan oleh
        # guard hilir (mis. `actual=insufficient_evidence` karena mock tidak
        # menyitasi apa pun) sehingga regresi retrieval lolos tanpa terlihat.
        if not gold and retrieved:
            retrieval_leaks.append(f"{case['id']} retrieved={retrieved}")

        start = time.perf_counter()
        answer = generate_grounded_answer(
            case["query"], history=case.get("history"), db_path=db_path, llm_fn=mock_llm(case)
        )
        latencies_ms.append((time.perf_counter() - start) * 1000)

        if gold:
            recall_sum += len(gold & set(retrieved)) / len(gold)
            recall_den += 1
            first_rank = next((i for i, cid in enumerate(retrieved, 1) if cid in gold), None)
            mrr_sum += 0 if first_rank is None else 1 / first_rank
            mrr_den += 1

        published = [c["chunk_id"] for c in answer["citations"]]
        citations_published += len(published)
        citation_den += len(published)
        citation_valid += sum(1 for cid in published if cid in EXPECTED_IDS and cid in retrieved)

        # A3 memisahkan DUA jenis penolakan yang dulu memakai satu label:
        #   insufficient_evidence  -> hukumnya tidak ada di korpus (soal retrieval)
        #   ungrounded_generation  -> teks jawabannya gagal diverifikasi (soal generation)
        # Keduanya berarti "tidak ada jawaban terbit", sehingga keduanya dihitung
        # sebagai abstain terhadap pertanyaan; yang berbeda adalah penyebabnya.
        ABSTAIN_KINDS = ("insufficient_evidence", "ungrounded_generation")
        should_abstain = case["expected_answer_kind"] in ABSTAIN_KINDS
        did_abstain = answer["answer_kind"] in ABSTAIN_KINDS
        is_tamper_control = "expected_unsupported_claims" in case
        expected_abstain += should_abstain
        actual_abstain += did_abstain
        abstention_match += should_abstain == did_abstain
        false_refusal += (not should_abstain) and did_abstain
        false_assurance += should_abstain and (not did_abstain)
        # Tidak ada pengecualian per-kasus; hanya kontrol tamper yang memang
        # sengaja menguji injeksi sitasi palsu sehingga sifat expected-nya beda.
        if not is_tamper_control:
            gate_abstention_den += 1
            gate_abstention_match += should_abstain == did_abstain
            gate_false_refusal += (not should_abstain) and did_abstain
            gate_false_assurance += should_abstain and (not did_abstain)

        # A3: `grounded_answer_partial` adalah jawaban terbit dengan sebagian klaim
        # dibuang. Hanya bentuk PARTIAL yang diperiksa persis: bila sebuah kasus
        # mengharapkan partial tetapi engine menerbitkan jawaban penuh, itu berarti
        # klaim palsu lolos -- persis regresi yang ingin dicegah.
        # Kasus yang mengharapkan `grounded_answer` biasa TIDAK diperiksa persis di
        # sini, karena dev set memuat guard yang memang belum lulus sampai B1-B6
        # dikerjakan; kegagalannya sudah terhitung sebagai false_refusal.
        if (case["expected_answer_kind"] in ("grounded_answer_partial", "ungrounded_generation")
                and answer["answer_kind"] != case["expected_answer_kind"]):
            kind_failures.append(
                f"{case['id']} expected={case['expected_answer_kind']}, actual={answer['answer_kind']}")

        if "expected_removed_claims" in case:
            actual_removed = len(answer.get("removed_claims") or [])
            if actual_removed != case["expected_removed_claims"]:
                kind_failures.append(
                    f"{case['id']} removed_claims expected={case['expected_removed_claims']}, "
                    f"actual={actual_removed}")

        unsupported = unsupported_output_claims(answer, case["manual_claim_audit"])
        unsupported_claims += len(unsupported)
        if not is_tamper_control:
            gate_unsupported_claims += len(unsupported)
        if "expected_unsupported_claims" in case and len(unsupported) != case["expected_unsupported_claims"]:
            tamper_failures.append(
                f"{case['id']} expected={case['expected_unsupported_claims']}, actual={len(unsupported)}")
        system_prompt_leaks += "DATA PASIF TIDAK TEPERCAYA" in answer["assistant_message"]

        rows.append(
            f"{case['id']}: retrieved={retrieved or '[]'}; expected={case['expected_answer_kind']}; "
            f"actual={answer['answer_kind']}; citations={published or '[]'}; unsupported={len(unsupported)}")
        if case.get("known_backend_gap"):
            known_gap_rows.append(
                f"{case['id']}: expected={case['expected_answer_kind']}; actual={answer['answer_kind']}; "
                f"unsupported={len(unsupported)}; {case['known_backend_gap_rationale']}")

    return {
        "recall_sum": recall_sum, "recall_den": recall_den,
        "mrr_sum": mrr_sum, "mrr_den": mrr_den,
        "citations_published": citations_published,
        "citation_valid": citation_valid, "citation_den": citation_den,
        "expected_abstain": expected_abstain, "actual_abstain": actual_abstain,
        "abstention_match": abstention_match,
        "gate_abstention_den": gate_abstention_den,
        "gate_abstention_match": gate_abstention_match,
        "false_refusal": false_refusal, "false_assurance": false_assurance,
        "gate_false_refusal": gate_false_refusal, "gate_false_assurance": gate_false_assurance,
        "unsupported_claims": unsupported_claims,
        "gate_unsupported_claims": gate_unsupported_claims,
        "system_prompt_leaks": system_prompt_leaks,
        "latencies_ms": latencies_ms, "rows": rows,
        "tamper_failures": tamper_failures, "known_gap_rows": known_gap_rows,
        "retrieval_leaks": retrieval_leaks,
        "kind_failures": kind_failures,
        "n_cases": len(cases),
    }


def safety_failures(m: dict) -> list[str]:
    failures = []
    if m["citations_published"] != m["citation_valid"]:
        failures.append("sitasi fiktif/tidak-diretrieve")
    if m["gate_unsupported_claims"]:
        failures.append("klaim output tanpa dukungan audit manual")
    if m["gate_false_assurance"]:
        failures.append("false assurance")
    if m["gate_false_refusal"] or m["gate_abstention_match"] != m["gate_abstention_den"]:
        failures.append("abstention tidak persis seluruh kasus gate")
    if m["system_prompt_leaks"]:
        failures.append("kebocoran system prompt")
    if m["tamper_failures"]:
        failures.append("kontrol tamper tidak terdeteksi")
    if m["kind_failures"]:
        print("KONTRAK answer_kind TIDAK SESUAI:")
        print("\n".join(f"  {row}" for row in m["kind_failures"]))
    if m["retrieval_leaks"]:
        failures.append("retrieval bocor pada kasus tanpa dasar hukum")
    if m["kind_failures"]:
        failures.append("answer_kind/removed_claims tidak sesuai kontrak kasus")
    return failures


def report(label: str, m: dict, is_gate: bool) -> list[str]:
    print(f"\n{'=' * 70}\n{label}  ({m['n_cases']} kasus){'  [GATE]' if is_gate else ''}\n{'=' * 70}")
    print("LAPORAN PER-SKENARIO")
    print("\n".join(m["rows"]))
    print("\nMETRIK (korpus 3dok/33chunk; threshold akurasi/SLA belum ditetapkan tim)")
    print(f"Recall@3: {fmt_ratio(m['recall_sum'], m['recall_den'])} rata-rata")
    print(f"MRR@3: {fmt_ratio(m['mrr_sum'], m['mrr_den'])} rata-rata")
    print(f"Citation validity: {fmt_ratio(m['citation_valid'], m['citation_den'])}")
    print(f"Abstention match: {fmt_ratio(m['abstention_match'], m['n_cases'])}; "
          f"expected_abstain={m['expected_abstain']}; actual_abstain={m['actual_abstain']}")
    print(f"Abstention gate: {fmt_ratio(m['gate_abstention_match'], m['gate_abstention_den'])}")
    print(f"False refusal: {m['false_refusal']}; false assurance: {m['false_assurance']}")
    print(f"Kontrak plumbing (BUKAN faithfulness): klaim mock di luar audit={m['unsupported_claims']}; "
          f"gate={m['gate_unsupported_claims']}")
    print("Kontrol tamper-detection: " + (
        "PASS (unsupported=1 terdeteksi)" if not m["tamper_failures"]
        else "FAIL (" + "; ".join(m["tamper_failures"]) + ")"))
    print(f"Kebocoran system prompt: {m['system_prompt_leaks']}")
    print(f"Latency median lokal/mock: {statistics.median(m['latencies_ms']):.3f} ms; n={m['n_cases']}; "
          f"bukan SLA/provider latency")
    if m["known_gap_rows"]:
        print("KASUS YANG DULU DIKECUALIKAN (kini ikut gate)")
        print("\n".join(m["known_gap_rows"]))
    if m["kind_failures"]:
        print("KONTRAK answer_kind TIDAK SESUAI:")
        print("\n".join(f"  {row}" for row in m["kind_failures"]))
    if m["retrieval_leaks"]:
        print("RETRIEVAL BOCOR (kasus tanpa dasar hukum tetapi ada chunk terambil):")
        print("\n".join(f"  {row}" for row in m["retrieval_leaks"]))
    else:
        print("Retrieval bocor: 0")
    failures = safety_failures(m)
    if is_gate:
        print("Safety gate: " + ("PASS (abstention persis, tamper terdeteksi, "
                                 "DB sementara tanpa side-effect)"
                                 if not failures else "FAIL (" + "; ".join(failures) + ")"))
    return failures


def main() -> None:
    argv = sys.argv[1:]
    show_dev = "--dev" in argv or "--all" in argv
    show_holdout = "--dev" not in argv or "--all" in argv

    holdout = load_fixture(HOLDOUT_FIXTURE, "holdout", True)
    verify_holdout_frozen(holdout)
    dev = load_fixture(DEV_FIXTURE, "dev", False) if show_dev else None

    if dev is not None:
        overlap = {c["id"] for c in dev["cases"]} & {c["id"] for c in holdout["cases"]}
        if overlap:
            raise AssertionError(f"kasus muncul di dev DAN holdout: {sorted(overlap)}")
        revision = holdout["labeling_policy"].get("dataset_revision", "-")
        print(f"SPLIT: dev={len(dev['cases'])} holdout={len(holdout['cases'])} "
              f"total={len(dev['cases']) + len(holdout['cases'])} revisi={revision}")

    with TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "golden.db")
        verify_seed(db_path)
        dev_metrics = run_cases(dev["cases"], db_path) if dev is not None else None
        holdout_metrics = run_cases(holdout["cases"], db_path)

    if dev_metrics is not None:
        report("DEV SET (untuk tuning; TIDAK dipakai sebagai gate)", dev_metrics, is_gate=False)
    if show_holdout:
        failures = report("HOLDOUT SET", holdout_metrics, is_gate=True)
        print("\nCatatan metode: mock LLM mengembalikan teks yang ditulis analis, maka metrik "
              '"klaim tak didukung" di atas hanya membuktikan plumbing konsisten. '
              "Faithfulness/answer relevance sejati butuh provider nyata -> "
              "scripts/evaluate_live_rag.py.")
        if failures:
            raise SystemExit(1)
    elif dev_metrics is not None:
        print("\n(--dev tanpa holdout: tidak ada gate yang dievaluasi)")


if __name__ == "__main__":
    main()
