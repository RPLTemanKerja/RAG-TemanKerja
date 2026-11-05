"""Verifikasi temuan lanjutan: A-1 (UI answer_kind), B-8 (MODEL env), B-9 (transaksi),
B-10 (tag sitasi ganda), UI-1 (metadata di UI).

Dijalankan mandiri: `python3 tests/test_step12.py`

A-1 adalah REGRESI yang sempat dibuat oleh perbaikan A3: backend sudah memisahkan
`ungrounded_generation` dari `insufficient_evidence`, tetapi UI hanya punya
special-case untuk `service_unavailable`, sehingga pengguna melihat
"Belum ada dasar hukum terverifikasi" untuk kasus yang backend-nya secara eksplisit
menyatakan dasar hukumnya ADA. Itu persis kesalahan informasi hukum yang K-3
perbaiki di backend -- setengahnya tertinggal di UI.

B-8, B-9, B-10 berasal dari audit (`docs/AUDIT_RAG_2026-11-05.md`) yang belum
tertutup oleh Tahap 1-3.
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
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import get_db  # noqa: E402
from app.rag import _CITE_RE, generate_grounded_answer  # noqa: E402
from scripts.seed_corpus import seed  # noqa: E402

INDEX = ROOT / "app" / "static" / "index.html"


def a1_ui_answer_kinds() -> None:
    """A-1: setiap answer_kind punya pesan yang berbeda di UI."""
    html = INDEX.read_text(encoding="utf-8")
    assert "function renderAssistant" in html

    # Pesan untuk ungrounded_generation harus BERBEDA dari insufficient_evidence.
    assert "ungrounded_generation" in html, "A-1: UI tidak menangani ungrounded_generation"
    assert "Jawaban tidak diterbitkan" in html, "A-1: tidak ada pesan khusus ungrounded"
    assert "grounded_answer_partial" in html, "A-1: UI tidak menangani jawaban partial"
    assert "Sebagian pernyataan dibuang" in html, "A-1: tidak ada pemberitahuan klaim dibuang"
    print("A-1.1) UI membedakan ungrounded_generation / partial / insufficient")

    # Jalankan logika UI dengan DOM tiruan: pesan tidak boleh tertukar.
    harness = _ui_harness(html)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "harness.js"
        path.write_text(harness, encoding="utf-8")
        result = subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr[:600]
    out = json.loads(result.stdout)

    ungrounded = " ".join(out["ungrounded"])
    insufficient = " ".join(out["insufficient"])
    assert "Jawaban tidak diterbitkan" in ungrounded
    assert "Belum ada dasar hukum terverifikasi" not in ungrounded, \
        "A-1: ungrounded masih memakai pesan 'dasar hukum tidak ada'"
    assert "Belum ada dasar hukum terverifikasi" in insufficient
    print("A-1.2) ungrounded TIDAK menampilkan 'belum ada dasar hukum terverifikasi'")

    partial = " ".join(out["partial"])
    assert "Sebagian pernyataan dibuang" in partial
    assert "2 pernyataan" in partial, f"A-1: jumlah klaim dibuang tidak disebut: {partial[:200]}"
    print("A-1.3) jawaban partial menyebut jumlah pernyataan yang dibuang")

    assert "Status diragukan" in " ".join(out["statuswarn"]), "UI-1: status_warning tidak tampil"
    assert "Format tidak lengkap" in " ".join(out["formatmiss"]), "UI-1: format_missing tidak tampil"
    print("UI-1.1) status_warning dan format_missing ditampilkan di UI")


def _ui_harness(html: str) -> str:
    """Bungkus JS UI dengan DOM tiruan agar renderAssistant dapat diuji tanpa browser."""
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    pre = """
const calls=[];
class El{
  constructor(){this.className='';this.innerHTML='';this.children=[];this.style={};this.textContent='';}
  appendChild(c){this.children.push(c);if(this.__isChat)calls.push(c);return c;}
  addEventListener(){} remove(){} select(){} focus(){} click(){}
  querySelector(){return null;} querySelectorAll(){return [];}
  setAttribute(){} getAttribute(){return null;}
}
const chatEl=new El(); chatEl.__isChat=true;
const document={createElement(){return new El();},
  querySelector(s){return s==='#chat'?chatEl:new El();},
  querySelectorAll(){return [];},body:new El(),addEventListener(){}};
const window={addEventListener(){},location:{}};
const navigator={};
const localStorage={getItem(){return null;},setItem(){},removeItem(){}};
const fetch=async()=>({ok:true,json:async()=>({})});
"""
    post = """
function run(kind, list, extra){
  calls.length=0;
  renderAssistant("pesan uji", list||[], kind, extra||{});
  const el=calls[calls.length-1];
  return (el.children||[]).map(c=>c.innerHTML);
}
const CHUNK={chunk_id:"x",article:"Pasal 40",topic:"pesangon",
             document_title:"PP 35/2021",content:"isi"};
const out={
  ungrounded: run("ungrounded_generation", [], {}),
  insufficient: run("insufficient_evidence", [], {}),
  partial: run("grounded_answer_partial", [CHUNK], {removedClaims:[{claim:"a"},{claim:"b"}]}),
  statuswarn: run("grounded_answer", [Object.assign({}, CHUNK, {status_warning:"Status peraturan: dicabut."})], {}),
  formatmiss: run("grounded_answer", [CHUNK], {formatMissing:["Langkah Konkret"]}),
};
console.log(JSON.stringify(out));
"""
    return pre + js + post


def b8_model_env() -> None:
    """B-8: model dapat diganti lewat environment, tanpa mengubah kode."""
    script = "import app.rag as r; print(r.MODEL)"
    base = subprocess.run([sys.executable, "-c", script], capture_output=True,
                          text=True, cwd=str(ROOT))
    assert base.returncode == 0, base.stderr
    default_model = base.stdout.strip()
    assert default_model, "B-8: MODEL kosong"

    env = {**os.environ, "TEMAN_KERJA_MODEL": "uji/model-palsu"}
    override = subprocess.run([sys.executable, "-c", script], capture_output=True,
                              text=True, cwd=str(ROOT), env=env)
    assert override.returncode == 0, override.stderr
    assert override.stdout.strip() == "uji/model-palsu", \
        f"B-8: env tidak dipakai (dapat {override.stdout.strip()!r})"
    print(f"B-8.1) MODEL default {default_model!r}; env override berfungsi")


def b9_atomic_transaction(db: str) -> None:
    """B-9: kegagalan generation tidak meninggalkan percakapan menggantung."""
    import app.server as server

    original = server.generate_grounded_answer

    def boom(*args, **kwargs):
        raise RuntimeError("provider meledak")

    server.generate_grounded_answer = boom
    server.DB_PATH = db
    srv = server.make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/v1/chat",
            data=json.dumps({"message": "apa itu PHK"}).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                code = resp.status
        except urllib.error.HTTPError as exc:
            code = exc.code
    finally:
        server.generate_grounded_answer = original
        srv.shutdown()

    assert code == 500, f"B-9: kegagalan internal harus 500, dapat {code}"
    conn = get_db(db)
    try:
        rows = [tuple(r) for r in conn.execute("SELECT role, COUNT(*) FROM messages GROUP BY role")]
    finally:
        conn.close()
    assert rows == [], f"B-9: percakapan menggantung tertinggal: {rows}"
    print("B-9.1) generation gagal -> 500, TIDAK ada pesan user menggantung di database")


def b10_multi_tag(db: str) -> None:
    """B-10: seluruh tag sitasi dipakai, bukan hanya yang pertama."""
    query = "Berapa pesangon saya? Saya PKWTT di-PHK setelah masa kerja 3 tahun."
    from app.rag import _search_evidence
    retrieved = [c["chunk_id"] for c in _search_evidence(query, None, db)]
    assert len(retrieved) >= 2, f"B-10: perlu >=2 chunk ter-retrieve, dapat {retrieved}"
    first, second = retrieved[0], retrieved[1]

    raw = (f"Uang pesangon untuk masa kerja tiga tahun sebesar 4 bulan upah.\n"
           f"[CITED_CHUNKS: {first}]\n"
           f"Pesangon diberikan satu bulan upah untuk masa kerja kurang dari satu tahun.\n"
           f"[CITED_CHUNKS: {second}]")
    assert len(_CITE_RE.findall(raw)) == 2

    answer = generate_grounded_answer(query, db_path=db, llm_fn=lambda _: raw)
    cited = [c["chunk_id"] for c in answer["citations"]]
    assert first in cited, f"B-10: tag pertama hilang ({cited})"
    assert second in cited, f"B-10: tag KEDUA hilang secara senyap ({cited})"
    print(f"B-10.1) dua tag sitasi -> keduanya terbit {cited}")


def li_verifikasi_nyata() -> None:
    """Temuan dari uji end-to-end dengan provider NYATA (bukan mock).

    Tiga bug ini hanya muncul pada jawaban LLM sungguhan, dan semuanya membuat
    pertanyaan yang paling penting -- pesangon -- DITOLAK meski jawabannya benar.
    """
    from app.verify import (extract_claims, extract_number_units,
                            unsupported_nominal_numbers)

    # LI.1: teks hukum Indonesia menulis angka dengan ejaan dalam kurung.
    # Pola lama gagal pada SEMUA bentuk ini, sehingga kutipan yang PERSIS
    # mengikuti pasal justru ditolak sebagai "angka tidak ada di bukti".
    cases = {
        "sebesar 0,5 (nol koma lima) kali ketentuan Pasal 40": ("0.5", "kali"),
        "sebesar 1 (satu) kali ketentuan Pasal 40": ("1", "kali"),
        "paling lama 6 (enam) bulan": ("6", "bulan"),
        "sebesar 4 bulan Upah": ("4", "bulan"),
    }
    for text, expected in cases.items():
        assert expected in extract_number_units(text), \
            f"LI.1: {text!r} -> {extract_number_units(text)}"
    assert extract_number_units("Putusan MK Nomor 21 Tahun 2017") == set(), \
        "LI.1: nomor peraturan kembali dibaca sebagai durasi"
    print("LI.1) angka dengan ejaan '(nol koma lima)' / '(enam)' terbaca benar")

    # LI.2: fakta pengguna bukan klaim hukum. "masa kerja 2 tahun" tidak akan
    # pernah ada di teks pasal, dan menolak jawaban karenanya adalah over-reject.
    evidence = ["Uang pesangon 3 tahun sampai kurang dari 4 tahun sebesar 4 bulan Upah."]
    assert unsupported_nominal_numbers("Masa kerja Anda 2 tahun.", evidence) == []
    assert unsupported_nominal_numbers("Uang pesangon sebesar 4 bulan upah.", evidence) == []
    bad = unsupported_nominal_numbers("Uang pesangon sebesar 40 bulan upah.", evidence)
    assert [item["value"] for item in bad] == ["40 bulan"]
    print("LI.2) angka NOMINAL diperiksa; fakta pengguna ('masa kerja 2 tahun') tidak")

    # LI.3: judul dan saran praktis bukan klaim hukum.
    answer = (
        "### Ringkasan Masalah\n"
        "**Pahami Komponen Hak yang Menjadi Dasar Pembayaran:**\n"
        "1. **Undang-Undang Nomor 6 Tahun 2023 Pasal 156**: Wajib membayar uang pesangon.\n"
        "Mintalah surat keterangan PHK resmi dari perusahaan.\n"
        "Periksa slip gaji terakhir untuk memastikan besaran upah.\n"
        "Uang pesangon wajib dibayar oleh pengusaha.\n"
    )
    claims = extract_claims(answer)
    assert not any(c.startswith("**Pahami") for c in claims), claims
    assert not any("Mintalah" in c for c in claims), claims
    assert not any("Periksa slip" in c for c in claims), claims
    assert any("uang pesangon" in c.lower() for c in claims), claims
    print("LI.3) judul, penomoran, dan saran praktis tidak dinilai sebagai klaim hukum")

    # LI.4: penanda daftar tidak boleh tertinggal saat isinya dibuang.
    from app.rag import _drop_unsupported_claims
    text = ("1. Kue cokelat dipanggang tiga puluh menit.\n"
            "2. Uang pesangon wajib dibayar oleh pengusaha.\n")
    kept, removed = _drop_unsupported_claims(text, evidence)
    assert len(removed) == 1, removed
    assert "1." not in kept, f"LI.4: penomoran yatim tertinggal: {kept!r}"
    assert kept.strip().startswith("2."), kept
    print("LI.4) penanda daftar ikut terbuang bersama kalimatnya (tidak ada '1.' yatim)")


def main() -> None:
    a1_ui_answer_kinds()
    b8_model_env()
    li_verifikasi_nyata()
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "step12.db")
        seed(db)
        b10_multi_tag(db)
        b9_atomic_transaction(db)
    print("STEP 12 (A-1, B-8, B-9, B-10, UI-1, LI) VERIFICATION: PASS")


if __name__ == "__main__":
    main()
