"""Teman Kerja chat API over stdlib HTTP (no third-party deps).

ponytail: stdlib ThreadingHTTPServer is the ceiling for this slice; upgrade
path to FastAPI + Uvicorn when OpenAPI specs / async router needed.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import logging
import os
import sqlite3
import threading
import time
import sys
import uuid
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
# Add project root to sys.path so direct execution `python3 app/server.py` works
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from urllib.parse import parse_qs, urlsplit

from app.cache import corpus_cache
from app.db import (DEFAULT_DB_PATH, create_session, get_corpus_version, get_db, init_db,
                    verify_session_token)
from app.documents import build_bipartite_draft, build_lbh_summary
from app.rag import generate_grounded_answer
from app.retriever import parse_decisions, search_law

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


class RateLimiter:
    """Sliding-window per-IP rate limiter (B-1). Default 60 RPM via env var."""

    def __init__(self, window_seconds: float = 60.0) -> None:
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int) -> tuple[bool, int]:
        if limit <= 0:
            return True, 0
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(self.window_seconds - (now - q[0])) + 1)
                return False, retry_after
            q.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_RATE_LIMITER = RateLimiter()


def reset_rate_limiter() -> None:
    _RATE_LIMITER.reset()


def _rate_limit_rpm() -> int:
    try:
        return int(os.environ.get("TEMAN_KERJA_RATE_LIMIT_RPM", "60"))
    except ValueError:
        return 60

_MIME = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "application/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}


ACCESS_LOG = logging.getLogger("teman_kerja.access")


def configure_logging(level: int = logging.INFO) -> None:
    """Siapkan handler JSON sederhana (C4). Aman dipanggil berulang."""
    if ACCESS_LOG.handlers:
        ACCESS_LOG.setLevel(level)
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    ACCESS_LOG.addHandler(handler)
    ACCESS_LOG.setLevel(level)
    ACCESS_LOG.propagate = False


def _compute_fingerprint(conn) -> str:
    digest = hashlib.sha256()
    for row in conn.execute("SELECT id, article, content FROM legal_chunks ORDER BY id"):
        digest.update(f"{row[0]}|{row[1]}|{row[2]}".encode("utf-8"))
    return digest.hexdigest()[:16]


def corpus_fingerprint(db_path: str) -> str:
    """Hash isi korpus (C4): menjawab "korpus versi apa yang menjawab ini?".

    Tanpa ini, jawaban lama tidak dapat direproduksi setelah korpus berubah,
    dan pertanyaan "apakah jawaban ini dibuat sebelum pasal X diperbaiki?"
    tidak punya jawaban. Di-cache per versi korpus: sebelumnya setiap request
    chat menghitung ulang hash seluruh chunk.
    """
    try:
        conn = get_db(db_path)
    except sqlite3.Error:
        return "unavailable"
    try:
        version = get_corpus_version(conn)
        return corpus_cache.get_or_build(db_path, version, "fingerprint",
                                         lambda: _compute_fingerprint(conn))
    except sqlite3.Error:
        return "unavailable"
    finally:
        conn.close()


class ApiHandler(BaseHTTPRequestHandler):
    server_version = "TemanKerja/0.1"

    def log_message(self, *args):  # HTTP access log tetap dimatikan
        # C4: akses HTTP mentah tidak dicatat (berisik, dan path bisa memuat
        # ID sesi). Yang dicatat adalah SATU baris JSON per request di
        # `_log_request`, berisi hanya field yang dibutuhkan untuk audit.
        pass

    def _log_request(self, request_id: str, started: float, **fields) -> None:
        """Catat satu request sebagai JSON terstruktur (C4).

        Tidak pernah memuat isi pesan pengguna maupun isi chunk -- hanya ID,
        status, dan angka. Ini menjaga agar log tetap dapat dibagikan saat
        debugging tanpa membocorkan keluhan pribadi.
        """
        record = {
            "request_id": request_id,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
            **fields,
        }
        ACCESS_LOG.info(json.dumps(record, ensure_ascii=False))

    # -- helpers ---------------------------------------------------------
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", os.environ.get("TEMAN_KERJA_CORS_ORIGIN", "*"))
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
                def _catalog():
                    return [dict(r) for r in conn.execute(
                        "SELECT id, title, type, number, year, official_url, status"
                        " FROM legal_documents ORDER BY year, number").fetchall()]
                catalog = corpus_cache.get_or_build(
                    DB_PATH, get_corpus_version(conn), "laws_catalog", _catalog)
                return self._send(200, [dict(item) for item in catalog])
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
        started = time.perf_counter()
        request_id = uuid.uuid4().hex[:12]
        path, _ = self._path()
        if path not in ("/api/v1/chat", "/api/v1/documents/draft"):
            return self._send(404, {"error": "not_found"})
        client_ip = self.client_address[0] if self.client_address else "unknown"
        allowed, retry_after = _RATE_LIMITER.allow(client_ip, _rate_limit_rpm())
        if not allowed:
            body = json.dumps({"error": "rate_limit_exceeded", "retry_after": retry_after},
                              ensure_ascii=False).encode("utf-8")
            self.send_response(429)
            self._cors()
            self.send_header("Retry-After", str(retry_after))
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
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
            history = [{"role": r["role"], "content": r["content"]}
                       for r in conn.execute(
                           "SELECT role, content FROM messages WHERE session_id = ?"
                           " ORDER BY created_at, rowid", (sid,))]
            row_st = conn.execute(
                "SELECT complaint_state FROM sessions WHERE id = ?", (sid,)).fetchone()
            try:
                complaint_state = json.loads(row_st["complaint_state"]) if row_st and row_st["complaint_state"] else {}
            except (ValueError, TypeError):
                complaint_state = {}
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
                kwargs = {"history": history, "db_path": DB_PATH,
                          "response_format": requested_format or "panduan"}
                if "complaint_state" in inspect.signature(generate_grounded_answer).parameters:
                    kwargs["complaint_state"] = complaint_state
                ans = generate_grounded_answer(message, **kwargs)
            except Exception:  # noqa: BLE001 - apa pun yang gagal harus tercatat
                # B-9: pesan pengguna dan balasannya disimpan dalam SATU transaksi.
                # Sebelumnya pesan user di-commit lebih dulu, sehingga kegagalan
                # generation meninggalkan percakapan menggantung: pertanyaan
                # tersimpan tanpa jawaban, dan giliran berikutnya melihat riwayat
                # yang tidak pernah dijawab sistem.
                self._log_request(request_id, started, endpoint="/api/v1/chat",
                                  session_id=sid, answer_kind="internal_error",
                                  message_chars=len(message))
                return self._send(500, {"error": "internal_error",
                                        "detail": "Permintaan gagal diproses. "
                                                  "Percakapan Anda tidak tersimpan sebagian."})
            finally:
                _LLM_SLOTS.release()
            self._log_request(
                request_id, started,
                endpoint="/api/v1/chat",
                session_id=sid,
                answer_kind=ans.get("answer_kind"),
                chunk_ids=[c.get("chunk_id") for c in ans.get("citations") or []],
                removed_claim_count=len(ans.get("removed_claims") or []),
                needs_clarification=bool(ans.get("needs_clarification")),
                cache_hit=bool(ans.get("cache_hit", False)),
                response_format=ans.get("response_format"),
                corpus_fingerprint=corpus_fingerprint(DB_PATH),
                history_turns=len(history),
                message_chars=len(message),
            )
            # B-9: pertanyaan dan jawaban ditulis bersama-sama.
            with conn:
                conn.execute("INSERT INTO messages (id, session_id, role, content)"
                             " VALUES (?, ?, 'user', ?)",
                             (str(uuid.uuid4()), sid, message))
                conn.execute("INSERT INTO messages"
                             " (id, session_id, role, content, citations, removed_claims)"
                             " VALUES (?, ?, 'assistant', ?, ?, ?)",
                             (str(uuid.uuid4()), sid, ans["assistant_message"],
                              json.dumps(ans["citations"], ensure_ascii=False),
                              json.dumps(ans.get("removed_claims") or [], ensure_ascii=False)))
                if "complaint_state" in ans:
                    conn.execute("UPDATE sessions SET complaint_state = ? WHERE id = ?",
                                 (json.dumps(ans["complaint_state"], ensure_ascii=False), sid))
        finally:
            conn.close()
        return self._send(200, {"session_id": sid, "session_token": session_token,
                                "request_id": request_id,
                                "corpus_fingerprint": corpus_fingerprint(DB_PATH), **ans})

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
            self._log_request(
                uuid.uuid4().hex[:12], time.perf_counter(),
                endpoint="/api/v1/documents/draft",
                kind=kind,
                legal_status=result.get("legal_status"),
                legal_basis_count=len(result.get("legal_basis") or []),
                rejected_citation_ids=rejected,
                consent=payload.get("consent") is True,
            )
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
                " c.verified_at, c.text_version, c.related_decisions,"
                " c.verification_note, c.content_hash,"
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
                "version": (row["text_version"] or
                            f"{row['document_type']} {row['document_number']} "
                            f"{row['document_year']} (identitas dari korpus)"),
                "verified_at": row["verified_at"],
                "text_version": row["text_version"],
                "related_decisions": parse_decisions(row["related_decisions"]),
                "verification_note": row["verification_note"],
                "content_hash": row["content_hash"],
                "provenance": (f"korpus terkurasi: {row['official_url']}"
                               if row["official_url"] else "korpus terkurasi (URL tidak tercatat)"),
                # Ditandai backend berdasarkan hasil query, bukan klaim klien.
                "verified_in_corpus": True,
            })
        return accepted, rejected
    finally:
        conn.close()


def corpus_gaps(db_path: str) -> dict:
    """Dokumen/chunk yang ada di seed JSON tetapi TIDAK ada di database (C7).

    Diukur sebelum perbaikan: DB lokal berisi 2 dokumen / 30 chunk, sedangkan
    seed berisi 3 dokumen / 33 chunk (UU 13/2003 hilang), dan `ensure_corpus`
    mengembalikan (0, 0) karena hanya memeriksa "kosong atau tidak". Akibatnya
    pertanyaan sah seperti "apa dasar hukum cuti haid" dijawab "tidak ada dasar
    hukum" pada DB yang benar-benar dipakai.
    """
    import json as _json
    from scripts.seed_corpus import SEED_DIR

    expected_docs: set[str] = set()
    expected_chunks: set[str] = set()
    for path in sorted(SEED_DIR.glob("*.json")):
        payload = _json.loads(path.read_text(encoding="utf-8"))
        expected_docs.add(payload["document"]["id"])
        expected_chunks |= {c["chunk_id"] for c in payload["chunks"]}

    conn = get_db(db_path)
    try:
        have_docs = {row[0] for row in conn.execute("SELECT id FROM legal_documents")}
        have_chunks = {row[0] for row in conn.execute("SELECT id FROM legal_chunks")}
    except sqlite3.OperationalError:
        have_docs, have_chunks = set(), set()
    finally:
        conn.close()
    return {
        "missing_documents": sorted(expected_docs - have_docs),
        "missing_chunks": sorted(expected_chunks - have_chunks),
        "expected_documents": len(expected_docs),
        "expected_chunks": len(expected_chunks),
        "have_documents": len(have_docs),
        "have_chunks": len(have_chunks),
    }


def ensure_corpus(db_path: str) -> tuple[int, int]:
    """Seed korpus hukum bila database masih kosong ATAU parsial.

    Fresh clone tidak menyertakan `data/teman_kerja.db` (gitignored), sehingga
    server tanpa langkah ini akan berjalan dengan korpus kosong dan setiap
    pertanyaan dijawab `insufficient_evidence` — kegagalan yang menyesatkan.

    C7: pemeriksaan "kosong atau tidak" saja tidak cukup. Database yang terisi
    SEBAGIAN (mis. sisa seed lama tanpa UU 13/2003) lolos pemeriksaan itu dan
    membuat pertanyaan sah gagal tanpa gejala. Sekarang kesenjangan terhadap
    seed dideteksi, dan seed dijalankan untuk menutupnya.

    Seeding memakai `INSERT OR REPLACE` per dokumen seed, sehingga isi yang
    sudah ada untuk dokumen yang sama diganti dengan versi seed. Dokumen
    tambahan hasil kurasi manual yang TIDAK ada di seed tidak disentuh.
    """
    from scripts.seed_corpus import seed

    gaps = corpus_gaps(db_path)
    if not gaps["missing_documents"] and not gaps["missing_chunks"]:
        return 0, 0
    if gaps["have_documents"]:
        # Sebagian sudah terisi: catat agar perilaku ini terlihat, bukan senyap.
        configure_logging()
        ACCESS_LOG.warning(json.dumps({
            "event": "corpus_partial",
            "missing_documents": gaps["missing_documents"],
            "missing_chunks_count": len(gaps["missing_chunks"]),
            "have": f"{gaps['have_documents']}/{gaps['have_chunks']}",
            "expected": f"{gaps['expected_documents']}/{gaps['expected_chunks']}",
        }, ensure_ascii=False))
    return seed(db_path)


def run_server(host: str = "127.0.0.1", port: int = 8000,
               db_path: str = DEFAULT_DB_PATH) -> None:
    global DB_PATH
    DB_PATH = db_path
    configure_logging(logging.DEBUG if os.environ.get("TEMAN_KERJA_DEBUG") else logging.INFO)
    init_db(db_path).close()
    docs, chunks = ensure_corpus(db_path)
    if chunks:
        print(f"Korpus kosong: di-seed {docs} dokumen / {chunks} chunk.", flush=True)
    srv = make_server(host, port)
    print(f"Teman Kerja server running at http://{host}:{srv.server_address[1]} (Press Ctrl+C to stop)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    run_server()
