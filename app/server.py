"""Teman Kerja chat API over stdlib HTTP (no third-party deps).

ponytail: stdlib ThreadingHTTPServer is the ceiling for this slice; upgrade
path to FastAPI + Uvicorn when OpenAPI specs / async router needed.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
# Add project root to sys.path so direct execution `python3 app/server.py` works
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from urllib.parse import parse_qs, urlsplit

from app.db import DEFAULT_DB_PATH, create_session, get_db, init_db, verify_session_token
from app.documents import build_bipartite_draft, build_lbh_summary
from app.rag import generate_grounded_answer
from app.retriever import search_law

DB_PATH = DEFAULT_DB_PATH
_ANON = "anonymous"
_STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_BODY_SIZE = 64 * 1024
# B8: batas panjang pesan. Diukur: pesan 62.422 karakter diterima `HTTP 200` dan
# diteruskan utuh ke tokenisasi + prompt, menaikkan biaya dan latensi tanpa
# manfaat. Cerita pekerja terlama yang teruji ~500 karakter, jadi 4.000 memberi
# ruang 8x lipat.
#
# CATATAN: ini batas yang dipilih untuk prototipe, BUKAN requirement. Dokumen RPL
# tidak menetapkan batas input (lihat REQUIREMENTS_AND_DECISIONS D-006/D-011).
# Angka ini harus dikonfirmasi tim sebelum dianggap final.
MAX_MESSAGE_CHARS = 4000
# B8: batas konkurensi panggilan LLM. Setiap panggilan menahan subprocess hingga
# 60 s x 2 percobaan; tanpa batas, satu klien dapat menghabiskan thread server.
# Permintaan melebihi batas ditolak jujur (503), bukan digantung.
MAX_CONCURRENT_LLM = 4
_LLM_SLOTS = threading.BoundedSemaphore(MAX_CONCURRENT_LLM)

_MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "application/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "TemanKerja/0.1"

    def log_message(self, *args):  # keep test output clean
        pass

    # -- helpers ---------------------------------------------------------
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Session-Token")

    def _send(self, code: int, obj) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _path(self) -> tuple[str, dict]:
        parts = urlsplit(self.path)
        p = parts.path
        if p != "/":
            p = p.rstrip("/")
        return p, parse_qs(parts.query)

    def _serve_static(self, rel: str) -> bool:
        target = (_STATIC_DIR / rel).resolve() if rel else None
        if not rel or target is None or _STATIC_DIR not in target.parents \
                and target != _STATIC_DIR:
            return False
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            return False
        body = target.read_bytes()
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type",
                         _MIME.get(target.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        return True

    # -- routing ---------------------------------------------------------
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        path, qs = self._path()
        if path in ("", "/", "/index.html"):
            if self._serve_static("index.html"):
                return
            return self._send(404, {"error": "not_found"})
        if path == "/static" or path.startswith("/static/"):
            rel = path[len("/static/"):] if path.startswith("/static/") else "index.html"
            if self._serve_static(rel or "index.html"):
                return
            return self._send(404, {"error": "not_found"})
        if path == "/api/v1/health":
            return self._send(200, {"status": "ok", "app": "teman-kerja"})
        if path == "/api/v1/laws/search":
            q = qs.get("q", [""])[0]
            return self._send(200, search_law(q, limit=5, db_path=DB_PATH))
        if path == "/api/v1/laws":
            conn = get_db(DB_PATH)
            try:
                rows = conn.execute(
                    "SELECT id, title, type, number, year, official_url, status"
                    " FROM legal_documents ORDER BY year, number").fetchall()
                return self._send(200, [dict(r) for r in rows])
            finally:
                conn.close()
        if path.startswith("/api/v1/sessions/"):
            sid = path[len("/api/v1/sessions/"):]
            if not sid or "/" in sid:
                return self._send(404, {"error": "not_found"})
            conn = get_db(DB_PATH)
            try:
                if not conn.execute("SELECT id FROM sessions WHERE id = ?",
                                    (sid,)).fetchone():
                    return self._send(404, {"error": "session_not_found"})
                # Token hanya diterima lewat header. Query string ikut tercatat di
                # access log browser/proxy dan riwayat Referer, jadi tidak dipakai.
                token = self.headers.get("X-Session-Token")
                if not verify_session_token(DB_PATH, sid, token):
                    return self._send(403, {"error": "Unauthorized session access"})
                msgs = conn.execute(
                    "SELECT id, role, content, citations, removed_claims, created_at FROM messages"
                    " WHERE session_id = ? ORDER BY created_at, rowid",
                    (sid,)).fetchall()
            finally:
                conn.close()
            out = []
            for m in msgs:
                try:
                    cit = json.loads(m["citations"]) if m["citations"] else None
                except ValueError:
                    cit = None
                # A3: klaim yang dibuang tetap dapat diaudit lewat riwayat sesi.
                try:
                    removed = json.loads(m["removed_claims"]) if m["removed_claims"] else []
                except ValueError:
                    removed = []
                out.append({"id": m["id"], "role": m["role"], "content": m["content"],
                            "citations": cit, "removed_claims": removed,
                            "created_at": m["created_at"]})
            return self._send(200, {"session_id": sid, "messages": out})
        return self._send(404, {"error": "not_found"})

    def do_POST(self):
        path, _ = self._path()
        if path not in ("/api/v1/chat", "/api/v1/documents/draft"):
            return self._send(404, {"error": "not_found"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length > MAX_BODY_SIZE:
            return self._send(413, {"error": "Payload too large"})
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return self._send(400, {"error": "invalid_json"})
        if path == "/api/v1/documents/draft":
            return self._handle_draft(payload)
        message = payload.get("message")
        if not isinstance(message, str) or not message.strip():
            return self._send(400, {"error": "message_required"})
        if len(message) > MAX_MESSAGE_CHARS:
            return self._send(400, {
                "error": "message_too_long",
                "max_chars": MAX_MESSAGE_CHARS,
                "actual_chars": len(message)})
        sid = payload.get("session_id")
        # Sama seperti GET: token hanya dari header, tidak dari body/query.
        session_token = self.headers.get("X-Session-Token")
        if sid and not verify_session_token(DB_PATH, sid, session_token):
            return self._send(403, {"error": "Forbidden: invalid session token"})
        if not sid:
            sid, session_token = create_session(DB_PATH, str(uuid.uuid4()))
        conn = get_db(DB_PATH)
        try:
            with conn:
                history = [{"role": r["role"], "content": r["content"]}
                           for r in conn.execute(
                               "SELECT role, content FROM messages WHERE session_id = ?"
                               " ORDER BY created_at, rowid", (sid,))]
                conn.execute("INSERT INTO messages (id, session_id, role, content)"
                             " VALUES (?, ?, 'user', ?)",
                             (str(uuid.uuid4()), sid, message))
            requested_format = payload.get("response_format")
            if requested_format is not None and not isinstance(requested_format, str):
                return self._send(400, {"error": "response_format_must_be_string"})
            # B8: batasi konkurensi panggilan provider.
            if not _LLM_SLOTS.acquire(blocking=False):
                return self._send(503, {
                    "error": "capacity_busy",
                    "detail": "Terlalu banyak permintaan sedang diproses. Coba lagi sesaat.",
                    "max_concurrent": MAX_CONCURRENT_LLM})
            try:
                ans = generate_grounded_answer(message, history=history, db_path=DB_PATH,
                                               response_format=requested_format or "panduan")
            finally:
                _LLM_SLOTS.release()
            with conn:
                conn.execute("INSERT INTO messages"
                             " (id, session_id, role, content, citations, removed_claims)"
                             " VALUES (?, ?, 'assistant', ?, ?, ?)",
                             (str(uuid.uuid4()), sid, ans["assistant_message"],
                              json.dumps(ans["citations"], ensure_ascii=False),
                              json.dumps(ans.get("removed_claims") or [], ensure_ascii=False)))
        finally:
            conn.close()
        return self._send(200, {"session_id": sid, "session_token": session_token, **ans})

    def _handle_draft(self, payload: dict):
        """FR-004 / FR-008: susun draf bipartit atau ringkasan LBH.

        Consent wajib eksplisit (`consent is True`); tanpa itu `documents.py`
        mengembalikan `consent_required`. Tidak ada pengiriman otomatis ke
        siapa pun -- hasilnya hanya untuk diunduh/dibagikan pengguna sendiri.

        A4: `citations[]` dari klien TIDAK dipercaya. Sebelumnya endpoint ini
        menerima `verified_in_corpus: true` kiriman klien tanpa satu pun query ke
        database, sehingga draf bisa memuat "Pasal 999" berlabel "diteruskan dari
        backend". Sekarang setiap sitasi direkonsiliasi ke `legal_chunks`; ID
        yang tidak ada atau isi yang tidak cocok ditolak.
        """
        kind = payload.get("kind") or "bipartit"
        facts = payload.get("facts") or {}
        if not isinstance(facts, dict):
            return self._send(400, {"error": "facts_must_be_object"})
        if kind == "lbh":
            result = build_lbh_summary(facts, payload.get("unknown"), payload.get("consent") is True)
        elif kind == "bipartit":
            citations = payload.get("citations") or []
            if not isinstance(citations, list):
                return self._send(400, {"error": "citations_must_be_array"})
            reconciled, rejected = reconcile_citations(DB_PATH, citations)
            result = build_bipartite_draft(facts, reconciled, payload.get("consent") is True)
            if rejected:
                result = {**result,
                          "rejected_citation_ids": rejected,
                          "reconciliation": "sitasi wajib cocok dengan korpus (A4)"}
        else:
            return self._send(400, {"error": "unknown_kind"})
        return self._send(200, {"kind": kind, **result})


def make_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), ApiHandler)


def reconcile_citations(db_path: str, citations: list) -> tuple[list[dict], list[str]]:
    """Ganti sitasi kiriman klien dengan data yang BENAR-BENAR ada di korpus (A4).

    Klien tidak dipercaya sama sekali: `verified_in_corpus` dari body diabaikan,
    dan `content` yang dikirim harus sama dengan isi di database (setelah
    normalisasi whitespace). Yang dikembalikan adalah metadata dari DB, bukan
    dari klien, sehingga draf tidak dapat memuat pasal atau kutipan karangan.

    Mengembalikan (sitasi_tersahkan, id_yang_ditolak).
    """
    if not citations:
        return [], []
    conn = get_db(db_path)
    try:
        accepted: list[dict] = []
        rejected: list[str] = []
        for item in citations:
            if not isinstance(item, dict):
                rejected.append(str(item)[:40])
                continue
            cid = item.get("chunk_id")
            if not isinstance(cid, str) or not cid:
                rejected.append(str(cid))
                continue
            row = conn.execute(
                "SELECT c.id, c.article, c.paragraph, c.topic, c.content, c.source_url,"
                " d.title AS document_title, d.type AS document_type,"
                " d.number AS document_number, d.year AS document_year,"
                " d.official_url"
                " FROM legal_chunks c JOIN legal_documents d ON d.id = c.document_id"
                " WHERE c.id = ?", (cid,)).fetchone()
            if row is None:
                rejected.append(cid)
                continue
            claimed_content = item.get("content")
            if isinstance(claimed_content, str) and claimed_content.strip():
                if " ".join(claimed_content.split()) != " ".join(row["content"].split()):
                    rejected.append(cid)  # ID sah tetapi kutipan diubah
                    continue
            accepted.append({
                "chunk_id": row["id"],
                "document_title": row["document_title"],
                "article": row["article"],
                "paragraph": row["paragraph"] or "",
                "topic": row["topic"],
                "content": row["content"],
                "official_url": row["official_url"],
                "source_url": row["source_url"],
                "document_type": row["document_type"],
                "document_number": row["document_number"],
                "document_year": row["document_year"],
                "version": f"{row['document_type']} {row['document_number']} "
                           f"{row['document_year']} (identitas dari korpus)",
                "provenance": (f"korpus terkurasi: {row['official_url']}"
                               if row["official_url"] else "korpus terkurasi (URL tidak tercatat)"),
                # Ditandai backend berdasarkan hasil query, bukan klaim klien.
                "verified_in_corpus": True,
            })
        return accepted, rejected
    finally:
        conn.close()


def ensure_corpus(db_path: str) -> tuple[int, int]:
    """Seed korpus hukum bila database masih kosong.

    Fresh clone tidak menyertakan `data/teman_kerja.db` (gitignored), sehingga
    server tanpa langkah ini akan berjalan dengan korpus kosong dan setiap
    pertanyaan dijawab `insufficient_evidence` — kegagalan yang menyesatkan.
    Seeding hanya dilakukan bila tabel dokumen kosong; isi yang sudah ada tidak
    pernah ditimpa agar data hasil kurasi manual tidak hilang diam-diam.
    """
    conn = get_db(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM legal_documents").fetchone()[0]
    except sqlite3.OperationalError:  # belum pernah diinisialisasi
        count = 0
    finally:
        conn.close()
    if count:
        return 0, 0
    from scripts.seed_corpus import seed

    return seed(db_path)


def run_server(host: str = "127.0.0.1", port: int = 8000,
               db_path: str = DEFAULT_DB_PATH) -> None:
    global DB_PATH
    DB_PATH = db_path
    init_db(db_path).close()
    docs, chunks = ensure_corpus(db_path)
    if chunks:
        print(f"Korpus kosong: di-seed {docs} dokumen / {chunks} chunk.", flush=True)
    srv = make_server(host, port)
    print(f"Teman Kerja server running at http://{host}:{srv.server_address[1]} (Press Ctrl+C to stop)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    run_server()
