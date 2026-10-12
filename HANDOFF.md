# HANDOFF: Ekspansi Korpus UU 6/2023, Multi-File Seeder & Fix Gitignore Teman Kerja
> Terakhir diperbarui: 2026-10-12 01:55 | Branch: main | Commit: 2839f6a (dirty)

### 1. Goal & Definition of Done
- **Goal:** Prioritas 1 — ekspansi korpus UU Cipta Kerja (UU No. 6/2023 klaster ketenagakerjaan): kurasi dari sumber resmi, seeding multi-file, dan penyesuaian test ranking yang terdampak.
- **Definition of Done (DoD):**
  - [x] Seed `data/seeds/uu_6_2023.json` (19 chunk: Pasal 42, 56, 57, 58, 59, 61, 61A, 64, 66, 77, 78, 79, 88C, 92, 151, 153, 154A, 156, 157) dengan provenance resmi.
  - [x] Seeder multi-file (`data/seeds/*.json`): 2 dokumen, 30 chunk di `data/teman_kerja.db`.
  - [x] Pesan fallback + banner UI menyebut cakupan PP 35/2021 dan UU 6/2023.
  - [x] Fix `.gitignore` (`data/` → `data/*`) agar seed baru terlacak git; `.db` tetap ignored.
  - [x] Test regresi disesuaikan (pesangon dua sumber, noisy-PHK mencakup 154A); e2e sukses deterministik memakai mock `llm_fn`, fallback diuji terpisah, dan live smoke hanya opt-in (`LIVE_PROVIDER_SMOKE=1`; default **SKIP**, bukan PASS); suite 7/7 PASS.

### 2. Current State
- **Status Proyek:** Working (korpus 2 dokumen / 30 chunk; RAG backend aktif; UI stabil).
- **Git State:** Modified: `.gitignore`, `AGENTS.md`, `HANDOFF.md`, `app/db.py`, `app/rag.py`, `app/server.py`, `app/static/index.html`, `scripts/seed_corpus.py`, `tests/test_step1.py`–`test_step4.py`; deleted `handoff.md` (lowercase duplikat); untracked `.agents/`, `data/seeds/uu_6_2023.json`, `tests/test_step6.py`, `tests/test_step7.py`.
- **Health Check:**
  - Build: PASS (Python stdlib murni, tanpa build step/bundler eksternal).
  - Tests: 7/7 PASS (re-run `for i in $(seq 1 7); do python3 tests/test_step$i.py; done` 2026-10-12 01:55; exit code 0 semua).
  - Dev Server / Runtime: — (tidak diverifikasi sedang berjalan pada grounding ini).

### 3. How to Run & Environment Setup (Reproducibility)
*Panduan konkret agar sesi baru bisa langsung menjalankan dan memverifikasi pekerjaan:*
- **Prerequisites:** Python 3.10+ (stdlib murni, tanpa pip dependencies). 9Router daemon pada port 20128 via `nine-api`; provider memiliki fallback deterministik aman jika offline.
- **Seed Corpus:** `python3 scripts/seed_corpus.py` (mengisi SQLite + FTS5 dari semua `data/seeds/*.json`: PP 35/2021 + UU 6/2023).
- **Start Dev / Service:** `python3 app/server.py` (Port: 8000).
- **Run Tests / Validation:**
  - `python3 tests/test_step1.py` sampai `python3 tests/test_step7.py`.
  - Suite lengkap: `for i in $(seq 1 7); do python3 tests/test_step$i.py; done`.
- **Smoke Test Endpoint / CLI:**
  - Health: `python3 -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health').read().decode())"`.
  - Legal search: `python3 -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/laws/search?q=pesangon').read().decode())"`.

### 4. Agent Activity & Command Log (High-Signal Audit Trail)
*Kronologi aksi agen dan eksekusi command penting (seperti git commit log untuk aksi agent). Tulis ringkas & efisien:*
- `[ACT-01]` **Repo audit & baseline**: Inspeksi struktur, source, tests, dan dokumen proyek; baseline commit `2839f6a` terdeteksi.
- `[ACT-02]` **Core DB dan corpus**: `app/db.py`, seed corpus, SQLite, dan FTS5 disiapkan untuk retrieval legal.
- `[CMD-01]` `python3 tests/test_step1.py` ➔ **PASS**: retrieval dasar dan seed corpus terverifikasi.
- `[CMD-02]` `python3 tests/test_step2.py` ➔ **PASS**: BM25/retriever lulus untuk skenario relevan, noisy, dan out-of-scope.
- `[ACT-03]` **RAG grounding**: `app/rag.py` menerapkan rekonsiliasi sitasi, penolakan citation tampering, multi-turn context, cuplikan konten terverifikasi, dan `needs_clarification`.
- `[CMD-03]` `python3 tests/test_step3.py` ➔ **PASS**: fallback, citation tampering rejection, dan provider fallback lulus.
- `[ACT-04]` **HTTP server & UI**: `app/server.py` menyediakan endpoint chat/session; `app/static/index.html` menyediakan UI vanilla dan penanganan token sesi.
- `[CMD-04]` `python3 tests/test_step4.py` ➔ **PASS**: health, laws, search, chat, history, validasi, dan 404 lulus.
- `[CMD-05]` `python3 tests/test_step5.py` ➔ **PASS**: root/static serving dan API lulus.
- `[ACT-05]` **RAG refinement**: Multi-turn retrieval, zero fake-citation fallback, citation content, dan klarifikasi otomatis diperkuat.
- `[CMD-06]` `python3 tests/test_step6.py` ➔ **PASS**: empat regresi RAG lulus.
- `[ACT-06]` **Security & reliability hardening**: `sessions.token` memakai `secrets.token_hex`; server memverifikasi bearer/header `X-Session-Token`, menolak body >64KB dengan 413; 9Router memakai timeout 15 detik dan fallback `provider_unavailable`; system prompt memiliki batas anti-prompt-injection.
- `[CMD-07]` `python3 tests/test_step7.py` ➔ **PASS**: payload oversized, session isolation, provider fallback, dan injection guard lulus.
- `[CMD-08]` `for i in $(seq 1 7); do python3 tests/test_step$i.py; done` ➔ **PASS 7/7**: seluruh suite hijau, seluruh exit code 0.
- `[CMD-09]` `git status --short && git log -n 5 --oneline` ➔ **PASS**: commit teratas `2839f6a`; working tree dirty sesuai daftar Current State.
- `[CMD-10]` `test -f AGENTS.md` ➔ **PASS**: `AGENTS.md` sudah ada di root dan tidak ditimpa (sesuai skill handoff §4: skip pembuatan).
- `[ACT-07]` **Ekspansi korpus UU 6/2023 (P1)**: unduh PDF klaster Naker resmi JDIH Kemnaker (10,7MB, 4200 baris teks); kurasi 19 pasal klaster ketenagakerjaan (TKA, PKWT, kompensasi, alih daya, waktu kerja/lembur, cuti, upah minimum, struktur skala upah, PHK, pesangon) dari PDF + putusan MK 168/PUU-XXI/2023 (JDIH BPK); tulis `data/seeds/uu_6_2023.json` dengan `source_url` BPK per chunk.
- `[ACT-08]` **Seeder multi-file**: `scripts/seed_corpus.py` loop `data/seeds/*.json` via `_seed_one()`; hasil `Seeded 2 document(s), 30 chunk(s)`.
- `[ACT-09]` **Penyesuaian terdampak korpus**: `app/retriever.py` menormalisasi token UMP; fallback `INSUFFICIENT` + banner UI menyebut PP 35/2021 dan UU 6/2023; `test_step1` (2 docs, ≥30 chunks); `test_step2` pesangon terima Pasal 40/156 di top-2, noisy-PHK mewajibkan 154A di top-3; `test_step3` memisahkan e2e sukses deterministik via mock `llm_fn` dari uji fallback, sedangkan live-provider smoke hanya berjalan bila `LIVE_PROVIDER_SMOKE=1` (default **SKIP**, bukan PASS).
- `[ACT-10]` **Fix `.gitignore`**: `data/` → `data/*` agar negasi `!data/seeds/` efektif; `uu_6_2023.json` kini untracked-terlihat, `.db` tetap ignored.
- `[CMD-11]` `for i in $(seq 1 7); do python3 tests/test_step$i.py; done` (2026-10-12) ➔ **PASS 7/7**: exit code 0 semua; probe retrieval UU6: `UMP`/`ump`/`UMP?` → 88C top-1; alih daya → {64, 66} top-2 (tanpa urutan); noisy → 154A top-3.
- `[CMD-12]` `for i in $(seq 1 7); do python3 tests/test_step$i.py; done` (re-run 2026-10-12 01:55, grounding refresh HANDOFF) ➔ **PASS 7/7**: exit code 0 semua, tanpa perubahan kode di antara kedua run.

### 5. Files In Flight & Changes
#### Files In Flight (Belum selesai / WIP / Perlu Review)
| File | Status | Catatan / Tindakan yang Diperlukan |
|---|---|---|
| `app/rag.py` | Working / perlu review lanjutan | Cakupan dua dokumen di teks fallback; 21 pemaknaan bersyarat MK belum masuk chunk (kandidat P5). |
| `app/static/index.html` | Stabil / shelved | Banner sudah menyebut PP 35/2021 + UU 6/2023; hindari revisi kosmetik tanpa requirement baru. |
| `handoff.md` (lowercase) | Deleted (duplikat) | File lama terhapus dari worktree (`D handoff.md`); pastikan commit berikutnya mencakup penghapusan ini agar tidak membingungkan. |
| `data/seeds/uu_6_2023.json` | Untracked / perlu commit | Seed baru 19 chunk; `git add` bersama `.gitignore` yang sudah diperbaiki. |
| `tests/test_step6.py`, `tests/test_step7.py` | Untracked / perlu commit | Regresi RAG + security; `git add` agar suite lengkap terlacak. |
| `HANDOFF.md` | Modified | Dokumen ini diperbarui berdasarkan grounding 2026-10-12 01:55. |

#### Files Touched (Berhasil diselesaikan di sesi ini)
- **Created:** `data/seeds/uu_6_2023.json` — 19 chunk klaster ketenagakerjaan UU 6/2023 (provenance JDIH Kemnaker + BPK, status berlaku).
- **Modified:** `scripts/seed_corpus.py` — seeder multi-file `data/seeds/*.json` via `_seed_one()`.
- **Modified:** `.gitignore` — `data/` → `data/*` agar seed terlacak, `.db` tetap ignored.
- **Modified:** `app/rag.py` — teks fallback menyebut cakupan PP 35/2021 dan UU 6/2023.
- **Modified:** `app/static/index.html` — banner menyebut PP 35/2021 dan UU 6/2023.
- **Modified:** `tests/test_step1.py`, `tests/test_step2.py`, `tests/test_step3.py` — penyesuaian ekspektasi dua dokumen.
- **Prior session:** `app/db.py`, `app/server.py`, hardening sesi/token, batas 64KB, timeout 15s, anti-injection; `tests/test_step6.py`, `tests/test_step7.py`.

### 6. Failed Attempts & Lessons Learned
*Daftar pendekatan yang DICOBA tapi TIDAK berhasil beserta alasannya, agar sesi baru TIDAK mengulang jalan buntu:*
- **Yang dicoba:** Mempertahankan asersi top-1 `Pasal 40` untuk query pesangon setelah korpus UU 6/2023 masuk.
  **Kenapa gagal:** BM25 kini menempatkan Pasal 156 UU 6/2023 (induk skala pesangon) di atas Pasal 40 PP 35/2021 (pelaksana) — keduanya sumber yang sama-sama benar.
  **Pelajaran / Arahan:** Saat dua regulasi mengatur hal yang sama, asersi harus menerima himpunan sumber valid di top-K, bukan satu top-1 usang.
- **Yang dicoba:** Mengandalkan negasi `.gitignore` `!data/seeds/` di bawah baris `data/`.
  **Kenapa gagal:** Git tidak bisa re-include path di dalam direktori yang sudah di-exclude; seed baru tetap ignored.
  **Pelajaran / Arahan:** Exclude isi direktori (`data/*`), bukan direktorinya, agar negasi subpath efektif.
- **Yang dicoba:** Menganggap UUID sesi saja sebagai security barrier.
  **Kenapa gagal:** UUID yang diketahui/tertebak atau bocor tidak membuktikan kepemilikan sesi; akses lintas sesi dapat terjadi tanpa token rahasia terpisah.
  **Pelajaran / Arahan:** UUID adalah identifier, bukan autentikator. Gunakan token acak `secrets.token_hex` dan verifikasi bearer/header `X-Session-Token` pada endpoint privat.
- **Yang dicoba:** Menjalankan subprocess/provider execution tanpa penanganan kegagalan terstruktur.
  **Kenapa gagal:** Unhandled subprocess execution/error dapat memutus request atau menghasilkan error mentah alih-alih fallback aman.
  **Pelajaran / Arahan:** Bungkus eksekusi dengan timeout 15 detik, tangani timeout/non-zero/exception, dan kembalikan status `provider_unavailable` tanpa membocorkan detail sensitif.
- **Yang dicoba:** Top-1 fallback ketika model memberi citation tidak valid atau chunk ID fiktif.
  **Kenapa gagal:** Melanggar zero-hallucination dan citation reconciliation karena sistem menciptakan ilusi dasar hukum.
  **Pelajaran / Arahan:** Jika `verified == []`, kembalikan `insufficient_evidence` dan `citations: []`.
- **Yang dicoba:** Menulis skill ke direktori global di luar workspace.
  **Kenapa gagal:** Sandbox `workspace-write` menolak operasi di luar repository.
  **Pelajaran / Arahan:** Simpan artefak tooling lokal di dalam workspace bila memang diperlukan.
- **Yang dicoba:** Evaluasi URL dengan `new URL(url, location.href)` tanpa guard input kosong.
  **Kenapa gagal:** String kosong menjadi URL halaman lokal, bukan fallback portal resmi.
  **Pelajaran / Arahan:** Validasi input kosong sebelum membuat objek URL dan gunakan fallback resmi JDIH Kemnaker.
- **Batasan P2 (terima-dengan-catatan):** Guard helm berbasis indikator sempit: `helm K3, bukan helm motor` dapat lolos karena `motor` membatalkan guard (perilaku aktual).
- **Warisan guard:** Belum dibatasi ke topik terakhir; urutan `APD` → topik baru → `Apa hak saya?` masih abstain mengikuti APD lama.
- **Verifikasi Pasal 104:** Kutipan ayat (2)+(3) cocok dengan redaksi resmi yang diberikan saat verifikasi, tetapi PDF primer tidak tersedia di repo untuk pencocokan ulang independen.
- **Status penerimaan:** Diterima-dengan-catatan atas otorisasi user, bukan fully accepted; gate cross-family **BELUM TERTUTUP**.

### 7. Next Steps & Immediate Priorities
*Fokus 100% pada RAG backend:*
1. **[Prioritas 1] Ekspansi korpus UU Cipta Kerja** — ✅ DONE 2026-10-12 (19 chunk UU 6/2023, 2 docs / 30 chunks, 7/7 PASS; re-verifikasi 01:55 tanpa perubahan kode).
2. **[Prioritas 2] Ekspansi korpus UU No. 13/2003** — Tambahkan teks terkurasi, metadata sumber/status hukum, dan chunk ID yang dapat direkonsiliasi.
3. **[Prioritas 3] Draf bipartit FR-004** — Bangun generator draf berdasarkan kronologi dan tuntutan, dengan sitasi backend terverifikasi.
4. **[Prioritas 4] Ringkasan LBH FR-008** — Bangun ekstraksi kasus terstruktur untuk rujukan bantuan hukum formal.
5. **[Prioritas 5] Golden dataset P7** — Susun skenario berlabel manual dan ukur Recall@K, MRR, citation validity, faithfulness, abstention, dan latency.
⚠️ **Blockers (bila ada):** — Tidak ada blocker teknis aktif; (a) validitas/provenance corpus baru tetap harus dikurasi sebelum diklaim terverifikasi; (b) 21 pemaknaan bersyarat MK 168/PUU-XXI/2023 belum masuk chunk — butuh keputusan kurasi sebelum P5.
