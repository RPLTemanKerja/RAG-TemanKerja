"""Step 5 verification: static single-page UI. Stdlib only.

Usage: python3 tests/test_step5.py  (exit code 0 on success)
"""

import http.client
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app.server as srv  # noqa: E402


def get(port, path):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    c.request("GET", path)
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read().decode()


def main() -> None:
    tmp = tempfile.mkdtemp()
    srv.DB_PATH = str(Path(tmp) / "t5.db")
    httpd = srv.make_server("127.0.0.1", 0)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    s, h, b = get(port, "/")
    ct = h.get("Content-Type", h.get("content-type", ""))
    assert s == 200, s
    assert "text/html" in ct, ct
    for needle in ("Teman Kerja", "PP No. 35 Tahun 2021", "Konsultasi Kasus",
                   "Katalog Regulasi", "localStorage", "/api/v1/chat",
                   "/api/v1/laws/search", "Mulai Sesi Baru"):
        assert needle in b, needle
    print("1) GET / ok")

    s2, h2, b2 = get(port, "/index.html")
    assert s2 == 200 and "text/html" in h2.get("Content-Type", ""), (s2, h2)
    assert "Teman Kerja" in b2
    print("2) GET /index.html ok")

    s3, _, b3 = get(port, "/static/index.html")
    assert s3 == 200 and "Teman Kerja" in b3, (s3, b3[:100])
    print("3) GET /static/index.html ok")

    s4, _, _ = get(port, "/api/v1/health")
    assert s4 == 200, s4
    print("4) api still ok")

    httpd.shutdown()
    print("STEP 5 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
