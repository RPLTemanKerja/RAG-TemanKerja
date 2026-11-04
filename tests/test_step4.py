"""Step 4 verification: HTTP API server. Stdlib only (http.client, threading).

Usage: python3 tests/test_step4.py  (exit code 0 on success)
"""

import http.client
import json
import shutil
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app.server as srv  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402


def req(conn, method, path, body=None, headers=None):
    data = json.dumps(body).encode() if body is not None else None
    req_headers = {"Content-Type": "application/json"} if data else {}
    req_headers.update(headers or {})
    conn.request(method, path, body=data, headers=req_headers)
    r = conn.getresponse()
    raw = r.read().decode()
    try:
        payload = json.loads(raw) if raw else None
    except ValueError:
        payload = raw
    return r.status, dict(r.getheaders()), payload


def main() -> None:
    tmp = tempfile.mkdtemp()
    db = str(Path(tmp) / "t4.db")
    seed(db)
    srv.DB_PATH = db
    if not hasattr(srv.ApiHandler, "_t4_mocked"):
        srv.generate_grounded_answer = lambda message, history=None, db_path=None, response_format="panduan": {
            "answer_kind": "grounded_answer",
            "assistant_message": f"Jawaban mock untuk: {message}",
            "citations": [{"chunk_id": "pp35-2021-pasal-40", "document_title": "PP 35/2021",
                           "article": "Pasal 40", "paragraph": "", "topic": "pesangon",
                           "official_url": "https://x", "source_url": "https://x",
                           "verified_in_corpus": True}],
            "needs_clarification": False}
        srv.ApiHandler._t4_mocked = True
    httpd = srv.make_server("127.0.0.1", 0)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def conn():
        return http.client.HTTPConnection("127.0.0.1", port, timeout=30)

    s, _, b = req(conn(), "GET", "/api/v1/health")
    assert s == 200 and b == {"status": "ok", "app": "teman-kerja"}, (s, b)
    print("1) health ok")

    s, _, b = req(conn(), "GET", "/api/v1/laws")
    assert s == 200 and isinstance(b, list), (s, b)
    assert any("35" in d.get("number", "") and "2021" in str(d.get("year", ""))
               for d in b), b
    print("2) laws ok ->", [d["id"] for d in b])

    s, _, b = req(conn(), "GET", "/api/v1/laws/search?q=pesangon")
    assert s == 200 and b, (s, b)
    assert any(r.get("article") == "Pasal 40" for r in b), b
    print("3) search ok ->", [r["article"] for r in b])

    c = conn()
    s, _, b = req(c, "POST", "/api/v1/chat",
                  {"message": "Saya di-PHK, apakah dapat pesangon?"})
    assert s == 200, (s, b)
    assert b.get("session_id") and b.get("session_token") and b.get("citations"), b
    assert b["answer_kind"] == "grounded_answer"
    sid, token = b["session_id"], b["session_token"]
    print("4) chat ok ->", sid)

    s, _, b = req(conn(), "GET", f"/api/v1/sessions/{sid}",
                  headers={"X-Session-Token": token})
    assert s == 200, (s, b)
    roles = [m["role"] for m in b["messages"]]
    assert roles == ["user", "assistant"], roles
    assert b["messages"][0]["content"].startswith("Saya di-PHK")
    print("5) session history ok ->", roles)

    s, _, _ = req(conn(), "POST", "/api/v1/chat", {"message": "   "})
    assert s == 400, s
    s, _, _ = req(conn(), "POST", "/api/v1/chat", {})
    assert s == 400, s
    print("6) empty validation ok")

    s, _, _ = req(conn(), "GET", "/api/v1/sessions/does-not-exist")
    assert s == 404, s
    print("7) 404 ok")

    # FR-011: katalog regulasi harus dapat dibaca tanpa mengetik apa pun.
    s, _, laws = req(conn(), "GET", "/api/v1/laws")
    assert s == 200 and isinstance(laws, list) and laws, (s, laws)
    assert all({"id", "title", "type", "number", "year", "status"} <= set(law) for law in laws), laws
    print("8) FR-011 katalog mengembalikan daftar peraturan ->", [law["id"] for law in laws])

    # FR-004 / FR-008: dokumen domain kini terjangkau lewat HTTP.
    facts = {"pekerja": "A", "pemberi_kerja": "B", "pokok_masalah": "upah belum dibayar",
             "kronologi": "dua bulan", "permintaan": "perundingan bipartit"}
    s, _, body = req(conn(), "POST", "/api/v1/documents/draft",
                     {"kind": "bipartit", "facts": facts})
    assert s == 200 and body["status"] == "consent_required", (s, body)
    assert body["consent"] is False and body["retention"] == "none", body
    print("9) FR-004 tanpa consent -> consent_required, tidak ada artefak dibuat")

    s, _, body = req(conn(), "POST", "/api/v1/documents/draft",
                     {"kind": "bipartit", "facts": facts, "consent": True, "citations": []})
    assert s == 200 and body["consent"] is True, (s, body)
    assert body["legal_status"] == "insufficient_evidence", body
    assert body["delivery"] == "user_download_or_share_only", body
    print("10) FR-004 dengan consent -> draf dibuat, tanpa sitasi abstain hukum")

    s, _, body = req(conn(), "POST", "/api/v1/documents/draft",
                     {"kind": "lbh", "facts": {"alias": "A", "masalah": "upah"},
                      "consent": True})
    assert s == 200 and body["kind"] == "lbh", (s, body)
    assert body["delivery"] == "user_download_or_share_only", body
    print("11) FR-008 ringkasan LBH terjangkau lewat HTTP")

    s, _, body = req(conn(), "POST", "/api/v1/documents/draft",
                     {"kind": "tidak-ada", "facts": {}})
    assert s == 400, (s, body)
    print("12) kind tidak dikenal ditolak")

    httpd.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
    print("STEP 4 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
