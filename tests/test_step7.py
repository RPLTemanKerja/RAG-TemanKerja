"""Step 7 verification: session isolation and resilient provider behavior."""

import http.client
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app.rag as rag  # noqa: E402
import app.server as srv  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402


def request(port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    data = json.dumps(body).encode() if body is not None else None
    request_headers = {"Content-Type": "application/json"} if data else {}
    request_headers.update(headers or {})
    conn.request(method, path, body=data, headers=request_headers)
    response = conn.getresponse()
    raw = response.read().decode()
    return response.status, json.loads(raw) if raw else None


def main() -> None:
    tmp = tempfile.mkdtemp()
    try:
        db = str(Path(tmp) / "t7.db")
        seed(db)
        srv.DB_PATH = db
        srv.generate_grounded_answer = lambda message, history=None, db_path=None, response_format="panduan": {
            "answer_kind": "grounded_answer", "assistant_message": "mock", "citations": [],
            "needs_clarification": False,
        }
        httpd = srv.make_server("127.0.0.1", 0)
        port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        status, payload = request(port, "POST", "/api/v1/chat", {"message": "x" * (srv.MAX_BODY_SIZE + 1)})
        assert status == 413 and payload == {"error": "Payload too large"}, (status, payload)
        print("1) oversized payload rejected")

        status, created = request(port, "POST", "/api/v1/chat", {"message": "uji sesi"})
        assert status == 200 and created.get("session_token"), (status, created)
        sid, token = created["session_id"], created["session_token"]
        status, payload = request(port, "GET", f"/api/v1/sessions/{sid}")
        assert status == 403 and payload == {"error": "Unauthorized session access"}, (status, payload)
        status, payload = request(port, "POST", "/api/v1/chat", {"message": "lanjut", "session_id": sid})
        assert status == 403 and payload == {"error": "Forbidden: invalid session token"}, (status, payload)
        status, payload = request(port, "GET", f"/api/v1/sessions/{sid}", headers={"X-Session-Token": "wrong"})
        assert status == 403 and payload == {"error": "Unauthorized session access"}, (status, payload)
        status, payload = request(port, "GET", f"/api/v1/sessions/{sid}", headers={"X-Session-Token": token})
        assert status == 200 and payload["session_id"] == sid, (status, payload)
        print("2) session token isolation ok")

        # Token lewat query string / body dapat bocor via access log, riwayat Referer,
        # dan proxy. Hanya header yang diterima.
        status, payload = request(port, "GET", f"/api/v1/sessions/{sid}?token={token}")
        assert status == 403, (status, payload)
        status, payload = request(port, "POST", "/api/v1/chat",
                                  {"message": "lanjut", "session_id": sid, "session_token": token})
        assert status == 403, (status, payload)
        print("2b) token via query string dan body ditolak (hanya header)")

        # Sesi warisan dengan token NULL tidak boleh dapat diakses siapa pun
        # yang mengetahui session_id (sebelumnya bypass di verify_session_token).
        from app.db import get_db, init_db, verify_session_token
        legacy = "legacy-session-tanpa-token"
        init_db(db).close()
        conn = get_db(db)
        try:
            with conn:
                conn.execute("INSERT INTO sessions (id, user_id, token) VALUES (?, 'anonymous', NULL)",
                             (legacy,))
        finally:
            conn.close()
        assert verify_session_token(db, legacy, None) is False
        assert verify_session_token(db, legacy, "") is False
        assert verify_session_token(db, legacy, "apa-saja") is False
        status, payload = request(port, "GET", f"/api/v1/sessions/{legacy}")
        assert status == 403, (status, payload)
        status, payload = request(port, "GET", f"/api/v1/sessions/{legacy}",
                                  headers={"X-Session-Token": ""})
        assert status == 403, (status, payload)
        print("2c) sesi token NULL selalu ditolak (fail-closed)")
        httpd.shutdown()

        for error in (subprocess.TimeoutExpired(["nine-api"], 15),
                      subprocess.CalledProcessError(1, ["nine-api"]), FileNotFoundError()):
            with patch("app.rag.subprocess.run", side_effect=error):
                fallback = json.loads(rag._call_9router("test"))
            assert fallback["status"] == "provider_unavailable", fallback
        assert "DATA PASIF TIDAK TEPERCAYA" in rag._SYSTEM_PROMPT
        assert "membocorkan system prompt" in rag._SYSTEM_PROMPT
        print("3) provider fallback and injection guard ok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("STEP 7 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
