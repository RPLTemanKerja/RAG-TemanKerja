"""Evaluasi perilaku RAG dengan provider LLM NYATA (C3).

Usage:
    python3 scripts/evaluate_live_rag.py                 # dilewati, exit 0
    LIVE=1 python3 scripts/evaluate_live_rag.py          # jalankan (memakai kuota provider)
    LIVE=1 python3 scripts/evaluate_live_rag.py --n 5    # lebih sedikit sampel

Kenapa skrip ini terpisah dari scripts/evaluate_rag.py
------------------------------------------------------
`evaluate_rag.py` memakai `mock_llm`: ia menguji KONTRAK deterministik backend,
bukan kualitas RAG. Metrik "faithfulness" di sana sirkular karena jawaban yang
dinilai adalah teks yang ditulis analis sendiri.

Skrip ini memanggil provider sungguhan sehingga dapat mengukur hal yang tidak
bisa diukur mock:

  - answer_kind sebenarnya (grounded / insufficient / service_unavailable)
  - latensi p50 & p95 dengan provider nyata
  - citation validity: apakah sitasi yang terbit benar-benar ada di korpus
  - answer relevance: apakah jawaban menjawab PERTANYAAN yang diajukan
    (dinilai manusia; skrip mencetak jawaban agar dapat dinilai)
  - faithfulness: dinilai manusia pada sampel yang sama

Skrip ini TIDAK memberi nilai faithfulness otomatis. Penilaian otomatis
faithfulness dengan LLM-judge belum ada dan tidak diklaim ada. Yang dicetak
adalah bahan untuk dinilai manusia, plus rekap latensi/kegagalan yang objektif.

Biaya: setiap sampel = 1 panggilan provider (median ~15 s). Default 10 sampel.
Jangan dijalankan di CI.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db  # noqa: E402
from app.rag import generate_grounded_answer  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402

# Pertanyaan sampel: campuran dalam ranah, bahasa awam, dan di luar ranah.
# Tujuannya bukan kelulusan, melainkan mengukur distribusi jawaban & latensi.
SAMPLES = [
    ("lurus", "Berapa pesangon saya? Saya bekerja 3 tahun PKWTT dan di-PHK."),
    ("lurus", "Apa dasar hukum cuti haid dan berapa hari?"),
    ("lurus", "Bagaimana ketentuan upah minimum provinsi?"),
    ("lurus", "Saya PKWT 2 tahun, apa hak kompensasi saya?"),
    ("awam", "Berapa pesangonnya?"),
    ("awam", "Bos saya belum bayar uang lembur sebulan, apa aturannya?"),
    ("awam", "Saya dipecat sepihak, apa hak saya?"),
    ("panjang", "Selamat pagi, saya pekerja swasta di Bandung sudah tiga tahun, "
                "kemarin dipanggil HRD dan di-PHK tanpa alasan jelas. Mohon penjelasan hak pesangon saya."),
    ("luar", "cara membuat kue bolu"),
    ("luar", "siapa presiden indonesia"),
]


def verdict_for(answer: dict, expected_chunk_ids: set[str]) -> dict:
    kind = answer["answer_kind"]
    published = [c["chunk_id"] for c in answer["citations"]]
    return {
        "answer_kind": kind,
        "n_citations": len(published),
        "citation_ids": published,
        # citation validity di sini hanya memeriksa ID ada di korpus,
        # BUKAN apakah kutipan mendukung klaim.
        "citations_exist_in_corpus": all(cid in expected_chunk_ids for cid in published),
        "answer_chars": len(answer.get("assistant_message", "")),
    }


def main() -> None:
    import os
    if os.environ.get("LIVE") != "1":
        print("LIVE EVAL DILEWATI: set LIVE=1 untuk memanggil provider sungguhan "
              "(memakai kuota, ~15 s per sampel).")
        return

    n = len(SAMPLES)
    argv = sys.argv[1:]
    if "--n" in argv:
        n = int(argv[argv.index("--n") + 1])

    with TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "live.db")
        seed(db_path)
        conn = get_db(db_path)
        corpus_ids = {row[0] for row in conn.execute("SELECT id FROM legal_chunks")}
        conn.close()

        rows = []
        for label, query in SAMPLES[:n]:
            start = time.perf_counter()
            answer = generate_grounded_answer(query, db_path=db_path)
            elapsed = time.perf_counter() - start
            v = verdict_for(answer, corpus_ids)
            rows.append({"label": label, "query": query, "elapsed_s": round(elapsed, 2),
                         **v, "answer": answer.get("assistant_message", "")})
            print(f"  [{label:<8}] {elapsed:5.1f}s  {v['answer_kind']:<22} "
                  f"cites={v['n_citations']}  {query[:52]}", flush=True)

    returned = [r for r in rows if r["answer_kind"] != "service_unavailable"]
    lat = [r["elapsed_s"] for r in returned]
    bad_kind = [r for r in rows if r["answer_kind"] == "service_unavailable"]
    bad_cite = [r for r in rows if not r["citations_exist_in_corpus"]]

    print("\nRINGKASAN")
    print(f"  sampel            : {len(rows)}")
    print(f"  service_unavailable: {len(bad_kind)}")
    print(f"  sitasi di luar korpus: {len(bad_cite)}")
    if lat:
        lat_sorted = sorted(lat)
        p95 = lat_sorted[max(0, int(round(0.95 * (len(lat_sorted) - 1))))]
        print(f"  latensi p50/p95   : {statistics.median(lat):.2f}s / {p95:.2f}s  (n={len(lat)})")
    by_kind: dict[str, int] = {}
    for r in rows:
        by_kind[r["answer_kind"]] = by_kind.get(r["answer_kind"], 0) + 1
    print(f"  distribusi kind   : {by_kind}")

    print("\nJAWABAN UNTUK DINILAI MANUSIA (answer relevance & faithfulness)")
    print("Skrip ini TIDAK menilai keduanya secara otomatis. Baca tiap jawaban,")
    print("lalu catat di docs/LIVE_EVAL_<tanggal>.md: n, skor, dan contoh kegagalan.")
    for r in rows:
        print(f"\n--- [{r['label']}] {r['query']}")
        print(f"    kind={r['answer_kind']} cites={r['citation_ids']}")
        print(f"    {r['answer'][:600]}")

    report = ROOT / f"docs/LIVE_EVAL_{time.strftime('%Y%m%d')}.md"
    if not report.exists():
        report.write_text(
            f"# LIVE EVAL {time.strftime('%Y-%m-%d')}\n\n"
            "> Dihasilkan `scripts/evaluate_live_rag.py LIVE=1`.\n"
            "> **Isi angka mentah. Penilaian faithfulness/answer relevance WAJIB diisi manusia.**\n\n"
            "## Metrik objektif\n\n"
            f"- sampel: {len(rows)}\n"
            f"- service_unavailable: {len(bad_kind)}\n"
            f"- sitasi di luar korpus: {len(bad_cite)}\n"
            + (f"- latensi p50/p95: {statistics.median(lat):.2f}s / "
               f"{sorted(lat)[max(0, int(round(0.95 * (len(lat) - 1))))]:.2f}s\n" if lat else "")
            + f"- distribusi answer_kind: {by_kind}\n\n"
            "## Penilaian manusia (ISI MANUAL)\n\n"
            "| # | pertanyaan | answer relevance (1-5) | faithfulness (1-5) | catatan |\n"
            "|---|---|---|---|---|\n"
            + "\n".join(f"| {i+1} | {r['query'][:60]} | _ | _ | |" for i, r in enumerate(rows))
            + "\n\n## Contoh kegagalan\n\n_tulis di sini; bila tidak ada, tulis \"tidak ditemukan\"_\n",
            encoding="utf-8")
        print(f"\nTemplate laporan dibuat: {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
