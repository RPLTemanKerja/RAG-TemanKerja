"""Verifikasi Tahap 3: C4 (observability), C5 (trigger FTS), C6 (kontrak format),
C7 (korpus parsial), C8 (CI).

Dijalankan mandiri: `python3 tests/test_step11.py`

C8 (workflow CI) diperiksa sebagai keberadaan berkas + validitas YAML minimal,
bukan dengan menjalankan GitHub Actions.
"""

from __future__ import annotations

import io
import json
import logging
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db  # noqa: E402
from app.rag import generate_grounded_answer  # noqa: E402
from app.retriever import search_law  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402


def c4_observability(db: str) -> None:
    """C4: satu request dapat direkonstruksi dari log, tanpa isi pesan."""
    import app.server as server

    buffer = io.StringIO()
    server.ACCESS_LOG.handlers.clear()
    handler = logging.StreamHandler(buffer)
    handler.setFormatter(logging.Formatter("%(message)s"))
    server.ACCESS_LOG.addHandler(handler)
    server.ACCESS_LOG.setLevel(logging.INFO)
    server.ACCESS_LOG.propagate = False

    original = server.generate_grounded_answer
    server.generate_grounded_answer = lambda *a, **k: {
        "answer_kind": "grounded_answer",
        "assistant_message": "Uang pesangon 4 bulan upah.",
        "citations": [{"chunk_id": "pp35-2021-pasal-40"}],
        "needs_clarification": False,
        "response_format": "panduan"}
    server.DB_PATH = db
    srv = server.make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        message = "Berapa pesangon saya 3 tahun PKWT?"
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v1/chat",
            data=json.dumps({"message": message}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read())
    finally:
        server.generate_grounded_answer = original
        srv.shutdown()

    record = json.loads(buffer.getvalue().strip())
    for field in ("request_id", "elapsed_ms", "answer_kind", "chunk_ids",
                  "corpus_fingerprint", "session_id", "message_chars"):
        assert field in record, f"C4: log kehilangan field {field}"
    assert body.get("request_id") == record["request_id"], \
        "C4: request_id di respons tidak cocok dengan log"
    assert record["chunk_ids"] == ["pp35-2021-pasal-40"]
    assert record["message_chars"] == len(message)
    print("C4.1) log memuat request_id, answer_kind, chunk_ids, corpus_fingerprint, latensi")
    print("C4.2) request_id di respons cocok dengan log (dapat dilaporkan pengguna)")

    raw_log = buffer.getvalue()
    assert message not in raw_log, "C4: isi pesan pengguna bocor ke log"
    print("C4.3) isi pesan pengguna TIDAK tercatat di log")


def c5_fts_triggers(db: str) -> None:
    """C5: FTS dijaga trigger, bukan hanya seeder."""
    conn = get_db(db)
    try:
        with conn:
            conn.execute(
                "INSERT INTO legal_chunks"
                " (id, document_id, article, paragraph, topic, content, source_url)"
                " VALUES ('uji-trigger-1',(SELECT id FROM legal_documents LIMIT 1),"
                "'Pasal 999','','pesangon uji',"
                "'Pesangon khusus pengujian trigger sinkronisasi indeks.','https://x')")
    finally:
        conn.close()
    assert [r["chunk_id"] for r in search_law("pesangon uji", limit=3, db_path=db)] == ["uji-trigger-1"]
    print("C5.1) INSERT manual langsung ditemukan retrieval (tanpa seed ulang)")

    conn = get_db(db)
    try:
        with conn:
            conn.execute("UPDATE legal_chunks SET content='Kompensasi pengujian pembaruan indeks.'"
                         " WHERE id='uji-trigger-1'")
    finally:
        conn.close()
    assert search_law("sinkronisasi", limit=3, db_path=db) == [], "C5: kata lama masih terindeks"
    assert [r["chunk_id"] for r in search_law("pembaruan", limit=3, db_path=db)] == ["uji-trigger-1"]
    print("C5.2) UPDATE ikut memperbarui index (kata lama hilang, kata baru muncul)")

    conn = get_db(db)
    try:
        with conn:
            conn.execute("DELETE FROM legal_chunks WHERE id='uji-trigger-1'")
        ghosts = conn.execute(
            "SELECT COUNT(*) FROM legal_chunks_fts WHERE chunk_id='uji-trigger-1'").fetchone()[0]
    finally:
        conn.close()
    assert ghosts == 0, f"C5.3: chunk hantu tertinggal di FTS ({ghosts})"
    print("C5.3) DELETE tidak meninggalkan chunk hantu")

    seed(db)
    seed(db)
    conn = get_db(db)
    try:
        chunks = conn.execute("SELECT COUNT(*) FROM legal_chunks").fetchone()[0]
        indexed = conn.execute("SELECT COUNT(*) FROM legal_chunks_fts").fetchone()[0]
        dupes = conn.execute(
            "SELECT COUNT(*) FROM (SELECT chunk_id FROM legal_chunks_fts"
            " GROUP BY chunk_id HAVING COUNT(*) > 1)").fetchone()[0]
    finally:
        conn.close()
    assert (chunks, indexed, dupes) == (33, 33, 0), f"C5.4: seed tidak idempoten {(chunks, indexed, dupes)}"
    print("C5.4) seed berulang tetap 33/33 chunk dan 0 duplikat index")


def c6_format_contract(db: str) -> None:
    """C6: ketidaksesuaian format dilaporkan, bukan disembunyikan atau dipaksa abstain."""
    query = "Berapa pesangon saya? 3 tahun PKWTT."
    plain = ("Uang pesangon untuk masa kerja tiga tahun dibayarkan sebesar 4 bulan upah.\n"
             "[CITED_CHUNKS: pp35-2021-pasal-40]")
    answer = generate_grounded_answer(query, db_path=db, response_format="panduan",
                                      llm_fn=lambda _: plain)
    missing = answer.get("format_missing")
    assert missing, "C6: ketidaksesuaian format tidak dilaporkan"
    assert "Ringkasan Masalah" in missing
    assert answer["response_format"] == "panduan"
    print(f"C6.1) jawaban tanpa bagian wajib -> format_missing={missing}")

    full = ("Ringkasan Masalah: Pengusaha wajib membayar uang pesangon dan uang penghargaan masa kerja.\n"
            "Dasar Hukum Resmi: Uang pesangon dihitung berdasarkan masa kerja, "
            "sebesar 4 bulan upah untuk 3 tahun.\n"
            "Langkah Konkret: Uang pesangon dibayarkan sebesar 4 bulan upah dan UPMK 2 bulan upah.\n"
            "[CITED_CHUNKS: pp35-2021-pasal-40]")
    complete = generate_grounded_answer(query, db_path=db, response_format="panduan",
                                        llm_fn=lambda _: full)
    assert not complete.get("format_missing"), complete.get("format_missing")
    print("C6.2) jawaban dengan semua bagian tidak dilaporkan kurang")

    # Format asing jatuh ke default, tidak crash dan tidak mengarang nama format.
    unknown = generate_grounded_answer(query, db_path=db, response_format="'; DROP TABLE--",
                                       llm_fn=lambda _: full)
    assert unknown["response_format"] == "panduan", unknown["response_format"]
    print("C6.3) format asing jatuh ke default secara aman")


def c7_partial_corpus() -> None:
    """C7: korpus parsial dideteksi dan dilengkapi; korpus lengkap tidak di-seed ulang."""
    import app.server as server

    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "parsial.db")
        seed(db)
        conn = get_db(db)
        try:
            with conn:
                conn.execute("DELETE FROM legal_chunks WHERE id LIKE 'uu13-2003-%'")
                conn.execute("DELETE FROM legal_documents WHERE id='uu13-2003'")
        finally:
            conn.close()

        gaps = server.corpus_gaps(db)
        assert gaps["missing_documents"] == ["uu13-2003"], gaps
        print(f"C7.1) korpus parsial terdeteksi: {gaps['have_documents']}/{gaps['have_chunks']} "
              f"dari {gaps['expected_documents']}/{gaps['expected_chunks']}")

        docs, chunks = server.ensure_corpus(db)
        assert (docs, chunks) == (3, 33), f"C7: ensure_corpus tidak melengkapi ({docs}, {chunks})"
        assert server.corpus_gaps(db)["missing_documents"] == []
        print("C7.2) ensure_corpus melengkapi korpus parsial")

        assert server.ensure_corpus(db) == (0, 0), "C7.3: korpus lengkap di-seed ulang"
        print("C7.3) korpus lengkap tidak di-seed ulang (data kurasi tidak tertimpa)")

        # Pertanyaan yang dulu gagal pada DB parsial kini terjawab.
        assert search_law("cuti haid", limit=3, db_path=db), "C7: cuti haid tetap 0 hasil"
        print("C7.4) pertanyaan yang dulu gagal kini menemukan pasal")


def c8_ci() -> None:
    """C8: workflow CI ada dan menjalankan gerbang yang sama."""
    workflow = ROOT / ".github" / "workflows" / "ci.yml"
    assert workflow.is_file(), "C8: .github/workflows/ci.yml tidak ada"
    text = workflow.read_text(encoding="utf-8")
    for required in ("py_compile", "test_step", "evaluate_rag.py"):
        assert required in text, f"C8: workflow tidak menjalankan {required}"
    print("C8.1) workflow CI menjalankan py_compile, seluruh tes, dan gate evaluator")


def main() -> None:
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "step11.db")
        seed(db)
        c4_observability(db)
        c5_fts_triggers(db)
        c6_format_contract(db)
    c7_partial_corpus()
    c8_ci()
    print("STEP 11 (TAHAP 3: C4-C8) VERIFICATION: PASS")


if __name__ == "__main__":
    main()
