"""Step 14 verification: metadata kurasi + MK 168, cache sadar versi,
leksikon + hybrid RRF, adapter HTTP LLM, complaint_state, guard negasi/tabel,
dan CORS/rate-limit (stdlib only, deterministik).

Dijalankan mandiri: `python3 tests/test_step14.py`
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import cache, rag, server  # noqa: E402
from app.db import get_db  # noqa: E402
from app.embeddings import OpenAICompatibleEmbeddingProvider  # noqa: E402
from app.llm import call_http_llm  # noqa: E402
from app.retriever import search_law  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402


def t14_1_curation_and_mk168(db_path: str) -> None:
    conn = get_db(db_path)
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(legal_chunks)")}
        for col in ("verified_at", "text_version", "related_decisions",
                    "verification_note", "content_hash"):
            assert col in cols, f"T14.1: kolom {col} hilang"
    finally:
        conn.close()

    def no_dups(pairs):
        dups = [k for k, n in Counter(k for k, _ in pairs).items() if n > 1]
        assert not dups, f"T14.1: key duplikat {dups}"
        return dict(pairs)

    for seed_file in sorted((ROOT / "data" / "seeds").glob("*.json")):
        json.loads(seed_file.read_text(encoding="utf-8"), object_pairs_hook=no_dups)

    uu6 = json.loads((ROOT / "data" / "seeds" / "uu_6_2023.json").read_text(encoding="utf-8"))
    mk_chunks = [c["chunk_id"] for c in uu6["chunks"]
                 if any("168/PUU-XXI/2023" in d for d in c.get("related_decisions", []))]
    assert len(mk_chunks) == 8, f"T14.1: diharapkan 8 chunk MK 168, dapat {len(mk_chunks)}"

    cap = {}
    res = rag.generate_grounded_answer(
        "Bagaimana ketentuan UMP?", db_path=db_path,
        llm_fn=lambda p: (cap.setdefault("p", p),
                          "Ringkasan Masalah: Pasal 88C mengatur penetapan upah minimum provinsi oleh Gubernur.\n"
                          "[CITED_CHUNKS: uu6-2023-pasal-88c]")[1],
    )
    assert res["answer_kind"] == "grounded_answer", res
    assert "<putusan_terkait>" in cap["p"], "T14.1: <putusan_terkait> tidak masuk prompt"
    assert any("168/PUU-XXI/2023" in d for d in res["citations"][0]["related_decisions"])

    # UI render check via Node.js
    html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    harness = """
const calls=[];
class El{constructor(){this.className='';this.innerHTML='';this.children=[];this.style={};this.textContent='';}
appendChild(c){this.children.push(c);if(this.__isChat)calls.push(c);return c;}
addEventListener(){} remove(){} select(){} focus(){} click(){}
querySelector(){return null;} querySelectorAll(){return [];} setAttribute(){} getAttribute(){return null;}}
const chatEl=new El(); chatEl.__isChat=true;
const document={createElement(){return new El();},querySelector(s){return s==='#chat'?chatEl:new El();},querySelectorAll(){return [];},body:new El(),addEventListener(){}};
const window={addEventListener(){},location:{}};const navigator={};
const localStorage={getItem(){return null;},setItem(){},removeItem(){}};const fetch=async()=>({ok:true,json:async()=>({})});
""" + js + """
renderAssistant("Ringkasan.", [{chunk_id:"x",article:"Pasal 88C",topic:"UMP",document_title:"UU 6/2023",verified_at:"2026-12-02",related_decisions:["Putusan MK 168/PUU-XXI/2023"],content:"isi"}], "grounded_answer", {});
console.log(calls[0].children.map(c=>c.innerHTML).join(" "));
"""
    with TemporaryDirectory() as tmp:
        hp = Path(tmp) / "h.js"
        hp.write_text(harness, encoding="utf-8")
        out = subprocess.run(["node", str(hp)], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert "Putusan terkait" in out.stdout and "168/PUU-XXI/2023" in out.stdout
    print("T14.1) metadata kurasi, MK 168 pada prompt/API/UI PASS")


def t14_2_caching_and_invalidation(db_path: str) -> None:
    cache.clear_all_caches()
    h0 = cache.retrieval_cache.stats()["hits"]
    r1 = search_law("pesangon", limit=3, db_path=db_path)
    r2 = search_law("pesangon", limit=3, db_path=db_path)
    assert r1 == r2 and cache.retrieval_cache.stats()["hits"] > h0

    conn = get_db(db_path)
    try:
        with conn:
            conn.execute("UPDATE legal_chunks SET topic='pesangon diupdate' WHERE id='uu6-2023-pasal-156'")
    finally:
        conn.close()
    m0 = cache.retrieval_cache.stats()["misses"]
    search_law("pesangon", limit=3, db_path=db_path)
    assert cache.retrieval_cache.stats()["misses"] > m0, "T14.2: cache tidak terinvalidasi setelah UPDATE"

    # FAQ response cache (opt-in)
    old_env = os.environ.get("TEMAN_KERJA_ENABLE_RESPONSE_CACHE")
    old_ask = rag.ask_llm
    calls = []
    try:
        os.environ["TEMAN_KERJA_ENABLE_RESPONSE_CACHE"] = "1"
        rag.ask_llm = lambda *_a, **_k: (
            calls.append(1),
            "Ringkasan Masalah: Pasal 88C mengatur penetapan upah minimum provinsi oleh Gubernur.\n"
            "Dasar Hukum Resmi: UU 6/2023 Pasal 88C.\n"
            "Langkah Konkret: Hubungi dinas tenaga kerja.\n"
            "[CITED_CHUNKS: uu6-2023-pasal-88c]",
        )[1]
        a1 = rag.generate_grounded_answer("Bagaimana ketentuan UMP?", db_path=db_path)
        a2 = rag.generate_grounded_answer("bagaimana   ketentuan UMP?", db_path=db_path)
        assert a1["answer_kind"] == "grounded_answer" and len(calls) == 1
        assert a2.get("cache_hit") is True and len(calls) == 1
        # PII & multi-turn MUST bypass FAQ cache
        rag.generate_grounded_answer("Bagaimana ketentuan UMP? hubungi 081234567890", db_path=db_path)
        rag.generate_grounded_answer("Bagaimana ketentuan UMP?", history=[{"role": "user", "content": "hi"}], db_path=db_path)
        assert len(calls) == 3
    finally:
        rag.ask_llm = old_ask
        if old_env is None:
            os.environ.pop("TEMAN_KERJA_ENABLE_RESPONSE_CACHE", None)
        else:
            os.environ["TEMAN_KERJA_ENABLE_RESPONSE_CACHE"] = old_env
    print("T14.2) cache korpus, retrieval, FAQ terverifikasi, dan invalidasi trigger PASS")


def t14_3_lexicon_and_hybrid(db_path: str) -> None:
    assert (ROOT / "data" / "lexicon_id.json").is_file()
    assert any(r["chunk_id"] == "pp35-2021-pasal-54" for r in search_law("resign", db_path=db_path))
    assert any(r["chunk_id"] == "uu6-2023-pasal-64" for r in search_law("outsourcing", db_path=db_path))
    assert any(r["chunk_id"] == "pp35-2021-pasal-50" for r in search_law("bolos 5 hari", db_path=db_path))
    assert any(r["chunk_id"] == "uu13-2003-pasal-81" for r in search_law("menstruasi", db_path=db_path))
    assert any(r["chunk_id"] == "uu6-2023-pasal-156" for r in search_law("pesanggon", db_path=db_path))
    assert search_law("THR", db_path=db_path) == []
    assert search_law("resep kue bolu", db_path=db_path) == []
    assert search_law("Saya buruh pabrik, berapa harga bitcoin sekarang?", db_path=db_path) == []

    # Unreachable external embedding provider must not crash
    prov = OpenAICompatibleEmbeddingProvider("http://127.0.0.1:1", "bge-m3", timeout=1)
    try:
        prov.embed(["pesangon"])
    except (urllib.error.URLError, OSError):
        pass
    print("T14.3) leksikon data-driven, koreksi salah ketik, dan hybrid RRF PASS")


def t14_4_http_llm_and_complaint_state(db_path: str) -> None:
    seen_msgs = []
    status_code = [200]

    class MockLLM(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            seen_msgs.append(body["messages"])
            if status_code[0] != 200:
                self.send_response(status_code[0])
                self.end_headers()
                return
            resp = json.dumps({"choices": [{"message": {"content": "OK"}}]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

    srv = HTTPServer(("127.0.0.1", 0), MockLLM)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        out = call_http_llm("SYS_RULE", "USER_Q", model="m", base_url=f"http://127.0.0.1:{port}", timeout=5)
        assert out == "OK" and seen_msgs[0][0]["role"] == "system" and seen_msgs[0][1]["role"] == "user"
        status_code[0] = 500
        err = json.loads(call_http_llm("SYS", "Q", model="m", base_url=f"http://127.0.0.1:{port}", timeout=5))
        assert err["status"] == "provider_unavailable"
    finally:
        srv.shutdown()

    # complaint_state across turns
    r1 = rag.generate_grounded_answer(
        "Berapa pesangon saya jika di-PHK? Saya pekerja PKWTT masa kerja 3 tahun.",
        db_path=db_path,
        llm_fn=lambda _: "Ringkasan Masalah: Pengusaha wajib membayar uang pesangon.\n[CITED_CHUNKS: uu6-2023-pasal-156]",
    )
    st1 = r1["complaint_state"]
    assert st1.get("employment_status") == "PKWTT" and st1.get("tenure_text") == "3 tahun"
    r2 = rag.generate_grounded_answer(
        "Apa hak pesangon saya?",
        history=[{"role": "user", "content": "Saya pekerja PKWTT masa kerja 3 tahun"}],
        db_path=db_path,
        complaint_state=st1,
        llm_fn=lambda _: "Ringkasan Masalah: Uang pesangon sebesar 4 bulan upah.\n[CITED_CHUNKS: pp35-2021-pasal-40]",
    )
    assert r2["needs_clarification"] is False, "T14.4: klarifikasi berulang padahal state sudah lengkap"
    print("T14.4) adapter HTTP LLM (system/user) dan complaint_state multi-turn PASS")


def t14_5_polarity_and_table_guards(db_path: str) -> None:
    # Inverted polarity -> rejected
    bad_pol = rag.generate_grounded_answer(
        "Apa hak pesangon saya jika di-PHK?", db_path=db_path,
        llm_fn=lambda _: "Ringkasan Masalah: Pengusaha tidak wajib membayar uang pesangon kepada pekerja.\n[CITED_CHUNKS: uu6-2023-pasal-156]",
    )
    assert bad_pol["answer_kind"] == "ungrounded_generation", bad_pol

    # Valid corpus negations -> PASS
    ok_haid = rag.generate_grounded_answer(
        "Apa ketentuan cuti haid?", db_path=db_path,
        llm_fn=lambda _: "Ringkasan Masalah: Pekerja perempuan tidak wajib bekerja pada hari pertama dan kedua pada waktu haid.\n[CITED_CHUNKS: uu13-2003-pasal-81]",
    )
    assert ok_haid["answer_kind"] == "grounded_answer", ok_haid

    ok_pkwt = rag.generate_grounded_answer(
        "Bolehkah PKWT ada masa percobaan?", db_path=db_path,
        llm_fn=lambda _: "Ringkasan Masalah: Perjanjian kerja waktu tertentu tidak dapat mensyaratkan adanya masa percobaan kerja.\n[CITED_CHUNKS: uu6-2023-pasal-58]",
    )
    assert ok_pkwt["answer_kind"] == "grounded_answer", ok_pkwt

    # Wrong table row -> rejected; right table row -> PASS
    bad_tbl = rag.generate_grounded_answer(
        "Berapa pesangon masa kerja 3 tahun PKWTT?", db_path=db_path,
        llm_fn=lambda _: "Ringkasan Masalah: Untuk masa kerja 3 tahun uang pesangon dibayarkan sebesar 8 bulan upah.\n[CITED_CHUNKS: pp35-2021-pasal-40]",
    )
    assert bad_tbl["answer_kind"] == "ungrounded_generation", bad_tbl

    ok_tbl = rag.generate_grounded_answer(
        "Berapa pesangon masa kerja 3 tahun PKWTT?", db_path=db_path,
        llm_fn=lambda _: "Ringkasan Masalah: Untuk masa kerja 3 tahun uang pesangon dibayarkan sebesar 4 bulan upah.\n[CITED_CHUNKS: pp35-2021-pasal-40]",
    )
    assert ok_tbl["answer_kind"] == "grounded_answer", ok_tbl
    print("T14.5) guard pembalikan negasi dan pemetaan baris tabel PASS")


def t14_6_cors_and_rate_limit(db_path: str) -> None:
    server.DB_PATH = db_path
    server.reset_rate_limiter()
    old_cors = os.environ.get("TEMAN_KERJA_CORS_ORIGIN")
    old_rpm = os.environ.get("TEMAN_KERJA_RATE_LIMIT_RPM")
    os.environ["TEMAN_KERJA_CORS_ORIGIN"] = "https://temankerja.example"
    os.environ["TEMAN_KERJA_RATE_LIMIT_RPM"] = "2"
    srv = server.make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/v1/health", timeout=5) as resp:
            assert resp.headers.get("Access-Control-Allow-Origin") == "https://temankerja.example"
        for _ in range(2):
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/v1/documents/draft",
                data=json.dumps({"kind": "lbh", "consent": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                assert resp.status == 200
        req3 = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v1/documents/draft",
            data=json.dumps({"kind": "lbh", "consent": False}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            urllib.request.urlopen(req3, timeout=5)
            raise AssertionError("T14.6: permintaan ke-3 seharusnya 429")
        except urllib.error.HTTPError as exc:
            assert exc.code == 429 and exc.headers.get("Retry-After")
    finally:
        srv.shutdown()
        server.reset_rate_limiter()
        if old_cors is None:
            os.environ.pop("TEMAN_KERJA_CORS_ORIGIN", None)
        else:
            os.environ["TEMAN_KERJA_CORS_ORIGIN"] = old_cors
        if old_rpm is None:
            os.environ.pop("TEMAN_KERJA_RATE_LIMIT_RPM", None)
        else:
            os.environ["TEMAN_KERJA_RATE_LIMIT_RPM"] = old_rpm
    print("T14.6) CORS terkonfigurasi dan rate limit 429 PASS")


def main() -> None:
    with TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "step14.db")
        assert seed(db_path) == (3, 33)
        t14_1_curation_and_mk168(db_path)
        t14_2_caching_and_invalidation(db_path)
        t14_3_lexicon_and_hybrid(db_path)
        t14_4_http_llm_and_complaint_state(db_path)
        t14_5_polarity_and_table_guards(db_path)
        t14_6_cors_and_rate_limit(db_path)
    print("STEP 14 VERIFICATION: PASS")


if __name__ == "__main__":
    main()
