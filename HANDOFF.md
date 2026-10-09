# HANDOFF: Vertical Slice MVP Teman Kerja — Grounded Legal RAG
> Terakhir diperbarui: 2026-10-10 01:28 | Branch: main | Commit: a7fd821

### 1. Goal & Definition of Done
- **Goal:** P0-P4 Vertical Slice MVP Teman Kerja: grounded legal RAG, verified citation reconciliation, zero-hallucination fallback, guest session, FTS5 search, single-page web UI.
- **Definition of Done (DoD):**
  - [x] Grounded legal RAG atas korpus PP 35/2021 (11 chunks, FTS5 BM25)
  - [x] Verified citation reconciliation (sitasi backend, tolak citation tampering)
  - [x] Zero-hallucination fallback untuk query out-of-scope
  - [x] Guest session (chat + riwayat per pemilik sesi)
  - [x] FTS5 search endpoint publik
  - [x] Single-page web UI (konsultasi + pencarian hukum)

### 2. Current State
- **Status Proyek:** Working
- **Git State:** Clean (di commit a7fd821, branch main)
- **Health Check:**
  - Build: PASS (stdlib only, tanpa build step)
  - Tests: 5/5 passed (test_step1–test_step5, semua `STEP N VERIFICATION: PASS`, exit 0)
  - Dev Server / Runtime: Verified di port 8000 (`python3 app/server.py`)

### 3. How to Run & Environment Setup (Reproducibility)
- **Prerequisites:** Python 3 stdlib only, no pip dependencies required. nine-api tersedia untuk LLM (tidak dipakai di slice ini; jawaban grounded dari retriever + template backend).
- **Seed Corpus:** `python3 scripts/seed_corpus.py` (mengisi SQLite + FTS5 dari `data/seeds/pp_35_2021.json`)
- **Start Dev / Service:** `python3 app/server.py` (Port: 8000)
- **Run Tests / Validation:** `python3 tests/test_step1.py`, `python3 tests/test_step2.py`, `python3 tests/test_step3.py`, `python3 tests/test_step4.py`, `python3 tests/test_step5.py`
- **Smoke Test Endpoint / CLI:** `curl localhost:8000/api/health` ➔ `{"status":"ok"}`; `curl "localhost:8000/api/laws/search?q=pesangon"` ➔ Pasal 43/40/52

### 4. Agent Activity & Command Log (High-Signal Audit Trail)
- `[ACT-01]` **Repo audit**: inspeksi root, manifest, tests aktual; ringkas implemented vs planned.
- `[ACT-02]` **Git init**: `git init` + commit baseline; `data/seeds` di-track, DB lokal di-ignore.
- `[CMD-01]` `python3 tests/test_step1.py` ➔ **PASS**: `STEP 1 VERIFICATION: PASS` (pesangon ➔ pasal-40/43/52).
- `[ACT-03]` **Core DB + seed**: `app/db.py` (skema SQLite), `scripts/seed_corpus.py`, seed PP 35/2021 11 chunks.
- `[ACT-04]` **Retriever**: `app/retriever.py` — FTS5 BM25 search + query sanitizer.
- `[CMD-02]` `python3 tests/test_step2.py` ➔ **PASS**: `STEP 2 VERIFICATION: PASS` (5 skenario: pesangon/kompensasi/SP3/out-of-scope/noisy).
- `[ACT-05]` **RAG engine + 9Router**: `app/rag.py` — citation reconciliation backend + zero-hallucination fallback.
- `[CMD-03]` `python3 tests/test_step3.py` ➔ **PASS**: `STEP 3 VERIFICATION: PASS` (fallback ok, tampering ditolak).
- `[ACT-06]` **HTTP server + session**: `app/server.py` — chat API stdlib, session persistence, public legal search.
- `[CMD-04]` `python3 tests/test_step4.py` ➔ **PASS**: `STEP 4 VERIFICATION: PASS` (7 checks: health/laws/search/chat/history/validation/404).
- `[ACT-07]` **Web UI + startup fixes**: `app/static/index.html` single-page UI; `sys.path.insert` fix + perbaiki log startup server.
- `[CMD-05]` `python3 tests/test_step5.py` ➔ **PASS**: `STEP 5 VERIFICATION: PASS` (4 checks: `/`, `/index.html`, `/static/index.html`, api).

### 5. Files In Flight & Changes
#### Files In Flight (Belum selesai / WIP / Perlu Review)
| File | Status | Catatan / Tindakan yang Diperlukan |
|---|---|---|
| — | — | Tidak ada; semua file sesi ini committed di a7fd821 |

#### Files Touched (Berhasil diselesaikan di sesi ini)
- **Created:** `data/seeds/pp_35_2021.json` — seed korpus PP 35/2021 (11 chunks)
- **Created:** `app/db.py` — skema SQLite + FTS5
- **Created:** `app/retriever.py` — FTS5 BM25 search + query sanitizer
- **Created:** `app/rag.py` — grounded answer + citation reconciliation + fallback
- **Created:** `app/server.py` — HTTP API stdlib (chat, session, search) port 8000
- **Created:** `app/static/index.html` — single-page web UI
- **Created:** `scripts/seed_corpus.py` — seeding korpus ke SQLite
- **Created:** `tests/test_step1.py` — verifikasi DB + seed + FTS5
- **Created:** `tests/test_step2.py` — verifikasi retriever (5 skenario)
- **Created:** `tests/test_step3.py` — verifikasi RAG (fallback, anti-tampering, e2e)
- **Created:** `tests/test_step4.py` — verifikasi HTTP API (7 checks)
- **Created:** `tests/test_step5.py` — verifikasi web UI + API (4 checks)

### 6. Failed Attempts & Lessons Learned
- **Yang dicoba:** Eksekusi langsung oleh parent (tanpa delegasi subagent)
  **Kenapa gagal:** Kebijakan sesi: parent delegation-only, eksekusi diblokir
  **Pelajaran / Arahan:** Semua eksekusi shell lewat subagent worker
- **Yang dicoba:** `python3 app/server.py` tanpa penyesuaian path
  **Kenapa gagal:** `ModuleNotFoundError` — sys.path kehilangan root direktori saat eksekusi skrip langsung
  **Pelajaran / Arahan:** Tambahkan `sys.path.insert(0, root)` di `app/server.py`; pola yang sama untuk entry-point langsung lainnya
- **Yang dicoba:** Menempelkan snippet import python mentah ke shell
  **Kenapa gagal:** Terminal hang (menunggu stdin / interpreter interaktif)
  **Pelajaran / Arahan:** Selalu bungkus verifikasi dalam file `tests/test_stepN.py`, jangan paste REPL ke shell
- **Yang dicoba:** Route `cbai/gpt-5.6-luna` di nine-router
  **Kenapa gagal:** Kuota exhausted (reset 5m)
  **Pelajaran / Arahan:** `ag/gemini-3.8-flash-high` sehat di nine-router sebagai fallback eksekusi
- **Yang dicoba:** (dihindari) 13 domain classes sebelum retrieval terbukti
  **Kenapa gagal:** Overengineering — abstraksi tanpa bukti retrieval bekerja
  **Pelajaran / Arahan:** SQLite FTS5 works out of the box dengan zero external deps; buktikan retrieval dulu, abstraksi kemudian

### 7. Next Steps & Immediate Priorities
1. **Multi-turn Clarification** — deteksi fakta pekerja yang hilang sebelum menyimpulkan (hindari analisis final prematur).
2. **Draf Aduan generator (FR-004)** — endpoint on-demand untuk draf surat Bipartit.
3. **Ringkasan Kasus untuk LBH (FR-008)** — ringkasan terstruktur untuk rujukan LBH.
4. **Golden dataset evaluation (P7)** — 15-20 skenario berlabel untuk metrik evaluasi RPL (Recall@K, MRR, citation validity, faithfulness, abstention, latency).
5. **Admin ingestion / curation pipeline (FR-010)** — alur kurasi admin untuk pembaruan korpus.
⚠️ **Blockers (bila ada):** —
