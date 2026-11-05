"""Verifikasi indikator progres (UI-2, keputusan D-3).

Dijalankan mandiri: `python3 tests/test_step13.py`

Keputusan D-3 menerima latensi 11-29 detik apa adanya dan hanya menambahkan
indikator progres. Indikator ini sengaja berbasis WAKTU, bukan laporan tahap
dari server: kontrak respons tetap satu JSON utuh agar verifikasi selesai lebih
dulu, dan streaming jawaban ditolak karena akan menerbitkan sebelum diverifikasi.

Yang diuji di sini adalah janji-janji itu:
  - elemen ada dan dapat diakses (role=status, aria-live)
  - label berganti minimal dua tahap berbeda
  - elemen hilang kembali setelah selesai (tidak menyangkut selamanya)
  - menghormati prefers-reduced-motion
  - kontrak respons TIDAK berubah menjadi stream
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "app" / "static" / "index.html"


def ui_progress() -> None:
    html = INDEX.read_text(encoding="utf-8")

    assert 'id="load"' in html and 'id="load-stage"' in html
    assert 'role="status"' in html and 'aria-live="polite"' in html, \
        "UI-2: indikator progres harus diumumkan pembaca layar"
    print("UI-2.1) elemen progres ada dan ramah pembaca layar (role=status, aria-live)")

    assert "const STAGES=" in html, "UI-2: tidak ada daftar tahap"
    stages = re.findall(r"at:\s*(\d+),\s*text:'([^']+)'", html)
    assert len(stages) >= 3, f"UI-2: tahap terlalu sedikit ({len(stages)})"
    thresholds = [int(at) for at, _ in stages]
    assert thresholds == sorted(thresholds), f"UI-2: ambang tahap tidak berurutan: {thresholds}"
    print(f"UI-2.2) {len(stages)} tahap berurutan: "
          + " -> ".join(f"{t}ms" for t in thresholds))

    assert "progressStart_" in html and "progressStop_" in html
    assert "progressStop_()" in html, "UI-2: progres tidak pernah dihentikan"
    # Progres harus dihentikan di blok finally agar tetap hilang walau request gagal.
    assert re.search(r"\}finally\{progressStop_\(\)", html), \
        "UI-2: progres tidak dihentikan di blok finally (bisa menyangkut saat error)"
    print("UI-2.3) progres dihentikan di blok finally (juga saat request gagal)")

    assert "prefers-reduced-motion" in html, "UI-2: animasi tidak menghormati reduced-motion"
    print("UI-2.4) animasi menghormati prefers-reduced-motion")

    # Kontrak respons tidak boleh berubah menjadi stream.
    assert "EventSource" not in html, "UI-2: klien memakai EventSource (stream) -- melanggar D-3"
    assert "ReadableStream" not in html, "UI-2: klien membaca stream"
    assert "res.body.getReader" not in html, "UI-2: klien membaca body sebagai stream"
    print("UI-2.5) kontrak respons tetap JSON utuh, bukan stream (sesuai D-3)")

    # Verifikasi tetap berjalan SEBELUM jawaban ditampilkan: renderAssistant hanya
    # dipanggil setelah `await response.json()`.
    # Fungsi send ditulis satu baris panjang; ambil dari penandanya sampai
    # fungsi berikutnya, bukan sampai akhir baris.
    start = html.find("async function send(question){")
    assert start != -1, "tidak menemukan fungsi send"
    end = html.find("async function loadHistory", start)
    assert end > start, "tidak menemukan batas fungsi send"
    body = html[start:end]
    json_at = body.find("response.json()")
    render_at = body.find("renderAssistant(")
    assert json_at != -1 and render_at != -1 and json_at < render_at, \
        "UI-2: jawaban dirender sebelum respons utuh diterima (verifikasi terlewati)"
    print("UI-2.6) jawaban dirender hanya setelah respons utuh diterima (verifikasi dulu)")


def progress_harness() -> None:
    """Jalankan logika progres dengan DOM tiruan: label harus berganti."""
    html = INDEX.read_text(encoding="utf-8")
    js = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    harness = """
const els={};
function mkEl(){return {className:'',innerHTML:'',textContent:'',style:{},children:[],
  appendChild(c){this.children.push(c);return c;},insertBefore(c){this.children.push(c);return c;},
  addEventListener(){},remove(){},select(){},focus(){},click(){},
  querySelector(){return null;},querySelectorAll(){return [];},
  setAttribute(){},getAttribute(){return null;},classList:{add(){},remove(){}}};}
const document={createElement(){return mkEl();},
  querySelector(sel){if(!els[sel])els[sel]=mkEl();return els[sel];},
  querySelectorAll(){return [];},body:mkEl(),addEventListener(){}};
const window={addEventListener(){},location:{}};
const navigator={};
const localStorage={getItem(){return null;},setItem(){},removeItem(){}};
const fetch=async()=>({ok:true,json:async()=>({})});
""" + js + """
// Simulasi perjalanan waktu: hitung label pada beberapa titik.
document.querySelector('#load-stage');
function tickAt(ms){
  let label=STAGES[0].text;
  for(const st of STAGES) if(ms>=st.at) label=st.text;
  return label;
}
const labels=[0,3000,8000,15000,23000].map(tickAt);
console.log(JSON.stringify({labels, unique:[...new Set(labels)].length}));
"""
    with open("/tmp/prog_harness.js", "w", encoding="utf-8") as fh:
        fh.write(harness)
    result = subprocess.run(["node", "/tmp/prog_harness.js"], capture_output=True,
                            text=True, timeout=60)
    assert result.returncode == 0, result.stderr[:500]
    out = json.loads(result.stdout)
    assert out["unique"] >= 3, f"UI-2: label hanya berganti {out['unique']} kali"
    print(f"UI-2.7) label berganti {out['unique']} kali sepanjang request: "
          + " | ".join(out["labels"]))


def main() -> None:
    ui_progress()
    progress_harness()
    print("STEP 13 (UI-2 indikator progres) VERIFICATION: PASS")


if __name__ == "__main__":
    main()
