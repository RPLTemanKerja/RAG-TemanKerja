# HANDOFF: Audit Hard-Gates RAG, Korpus, Guard, dan Evaluasi
> Terakhir diperbarui: 2026-11-04 | Branch: fix/rag-live-gagal | P0-P3 selesai (§10-13); audit provider nyata + 2 fix kritis (§14)

### 1. Goal & Definition of Done
- **Goal:** Menjaga konteks teknis proyek RAG ketenagakerjaan pasca audit mendalam (statis, dinamis, adversarial) pada seluruh hard-gates keamanan, kebenaran hukum, evaluasi golden set, dan tata kelola kepemilikan data.
- **Definition of Done (DoD):**
  - [x] **P1 — ekspansi UU 6/2023:** 19 chunk sumber BPK; seeder multi-file; normalisasi UMP; fallback/banner dan tes retrieval/e2e diperbarui; suite 7/7 PASS.
  - [x] **P2 — ekspansi UU 13/2003 dan guard:** 3 chunk Pasal 81/86/104, koreksi Pasal 104(2–3), guard APD/helm/cuti melahirkan, probe; suite 7/7 PASS.
  - [x] **P3–P5 — dokumen & evaluasi:** fungsi draf bipartit/ringkasan LBH dengan consent eksplisit dan tanpa kirim otomatis; golden set 21 kasus dan evaluator; tes dokumen 9/9 PASS.
  - [x] **Audit Hard-Gates & Adversarial Test:** 10 hard-gates diuji dan dipetakan (2 LULUS, 7 GAGAL, 1 UNKNOWN).
  - [x] **Graphify Code Knowledge Graph:** visualisasi dan pemetaan AST 20 berkas kode ke `graphify-out/` (114 node, 253 edge, 9 community).
  - [ ] **Gate cross-family belum tertutup (BLOCKED / OPEN):** review independen via Claude unavail dari sisi provider; kualitas gate tidak boleh didegradasi tanpa izin.
  - [ ] **5 Prioritas Perbaikan Hard-Gates:** penanganan gap semantik sitasi, guard helm campuran & riwayat, otentikasi session token, PII/retensi, dan persistensi provenance/versi.

### 2. Current State
- **Status Proyek:** In Progress (Audit Selesai; Temuan Hard-Gates Perlu Remediasi).
- **Git State:** Branch `main`, HEAD `ca90bcc`; status kerja:
  - Modified: `HANDOFF.md`
  - Untracked: (tidak ada — semua artefak proyek sudah dilacak)
  - Ignored: `graphify-out/`, `.agents/`, `[MATERI*]`, `data/teman_kerja.db`
  - Git log 5 commit terakhir:
    * `ca90bcc` P3-P5: domain documents + golden eval, terima-dengan-catatan
    * `58bee9b` P2: guard helm/history + koreksi 104(2-3), terima-dengan-catatan
    * `a5d7de7` P2: ekspansi korpus UU 13/2003 (pasal 81/86/104) + probe + guard APD
    * `386714a` P1: ekspansi korpus UU 6/2023 + fix retrieval UMP + ketatkan test
    * `2839f6a` docs: generate HANDOFF.md via handoff skill
- **Runtime Environment:**
  - Python: `3.14.8` (stdlib)
  - SQLite: `3.51.2` (dengan ekstensi FTS5 terintegrasi)
- **Health Check & Tests Aktual:**
  - Build/Syntax: `py_compile` exit 0 (seluruh modul Python valid tanpa error sintaks).
  - Deterministic Tests:
    * `python3 tests/test_step1.py` ➔ **PASS** (exit 0)
    * `python3 tests/test_step2.py` ➔ **PASS** (exit 0)
    * `python3 tests/test_step3.py` ➔ **PASS** (exit 0)
    * `python3 tests/test_step6.py` ➔ **PASS** (exit 0)
    * `python3 tests/test_documents.py` ➔ **PASS 9/9** (exit 0)
  - Golden Set Evaluator (`python3 scripts/evaluate_rag.py`):
    * Recall@3: `1.000` (17/17)
    * MRR: `0.941`
    * Validity: `1.000`
    * Abstention: `19/21` (18/18 pada baseline teruji)
    * False-assurance: `2` (terdeteksi pada celah semantik A02/A04)
    * Unsupported claims: `3`
  - Safe-Skipped Tests (dikoreksi 2026-11-04):
    * `tests/test_step4.py`, `test_step5.py`, `test_step7.py` **tidak lagi di-skip** — ketiganya sudah dijalankan dan **PASS (exit 0)**. Klaim skip sebelumnya mencerminkan sesi audit yang tidak mengeksekusinya, bukan tes yang rusak.
    * Suite lengkap terkini: **8/8 PASS** (`test_step1..7` + `test_documents`), `py_compile` exit 0, `scripts/evaluate_rag.py` exit 0.
    * `scripts/seed_corpus.py` tetap di-SKIP pada mode audit (menghindari penulisan/reset DB lokal tanpa mandat).
- **Catatan Risiko / Celah Hard-Gates:**
  * Sitasi semata mencocokkan ID di database tanpa semantic claim verification.
  * Guard helm K3 campuran bocor pada kalimat majemuk (`helm K3 wajib, bukan helm motor`).
  * Guard inheritance memeriksa 6 riwayat percakapan tanpa pembatas pergantian topik.
  * Autentikasi sesi mengizinkan token `NULL`/legacy dan token dikirim via query string.
  * Chat disimpan mentah (plaintext) dan diteruskan ke provider LLM tanpa redaksi PII maupun retensi TTL.
  * Provenance dan version tidak dipersist ke tabel database dokumen.
  * Gate cross-family tertahan (provider Claude unavail).

### 3. How to Run & Environment Setup (Reproducibility)
- **Prerequisites:** Python 3.14+ (stdlib), SQLite 3.51+; gateway 9Router aktif di `http://127.0.0.1:20128`. Kredensial tidak boleh ditulis di repo/dokumen.
- **Knowledge Graph CLI:** `graphify extract . --code-only` lalu `graphify cluster-only . --no-label` (artefak di `graphify-out/`).
- **Seed Corpus:** `python3 scripts/seed_corpus.py` (memuat `data/seeds/*.json` ke SQLite/FTS).
- **Start Dev Server:** `python3 app/server.py` (port 8000).
- **Run Tests / Validation:**
  - `python3 -m py_compile app/*.py tests/*.py scripts/*.py`
  - `for t in tests/test_step1.py tests/test_step2.py tests/test_step3.py tests/test_step6.py; do python3 $t; done`
  - `python3 tests/test_documents.py`
  - `python3 scripts/evaluate_rag.py`
- **Smoke Test Endpoint:** `python3 -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health').read().decode())"`.

### 4. Agent Activity & Command Log (High-Signal Audit Trail)
- `[ACT-01]` **Graphify Knowledge Graph**: Jalankan ekstraksi AST pada 20 file kode, kelompokkan dalam 9 community (114 node, 253 edge), hasilkan `graph.json`, `graph.html`, dan `GRAPH_REPORT.md` di `graphify-out/`. Verifikasi `.gitignore` sudah mengecualikan `graphify-out/`.
- `[CMD-01]` `graphify extract . --code-only && graphify cluster-only . --no-label` ➔ **PASS**: 114 nodes, 253 edges, 9 communities.
- `[ACT-02]` **Audit Statis & Dinamis Hard-Gates**: Evaluasi 10 gerbang kepatuhan arsitektur, keamanan data, dan integritas hukum:
  1. **Sitasi ID dari retrieval**: **LULUS** (`app/rag.py:133-139`) — Sitasi diverifikasi terhadap daftar ID chunk yang di-retrieve; ID fiktif ditolak (`insufficient_evidence`).
  2. **Sitasi mendukung klaim**: **GAGAL** (`app/rag.py:140-143`) — Backend hanya memverifikasi kecocokan ID sumber. Contoh adversarial: klaim Putusan MK dengan sitasi ID sah UMP tetap lolos sebagai grounded. Pada evaluator (`evaluate_rag.py:143-159`), kasus A02/A04 di-exclude dari safety gate evaluator (`known_backend_gap`).
  3. **Helm K3 campuran**: **GAGAL** (`app/rag.py:34`) — Pola regex `_HELM_NON_K3_RE` bocor pada kasus kalimat majemuk `helm K3 wajib, bukan helm motor` sehingga lolos ke Pasal 86 alih-alih di-guard.
  4. **Guard inheritance**: **GAGAL** (`app/rag.py:89-95`) — Memeriksa hingga 6 riwayat obrolan terdahulu tanpa membatasi apakah konteks topik terakhir sudah berganti.
  5. **Consent & no-auto-send**: **LULUS** (`app/documents.py`) — Fungsi penyusunan dokumen bipartit/LBH murni, parameter consent default `false`, no-auto-send, framing fakta `menurut pengguna`.
  6. **Session ownership**: **GAGAL** (`app/db.py:86-90`) — Mengizinkan token `NULL`/legacy untuk kompatibilitas mundur; token disimpan plaintext di DB dan diterima melalui query parameter URL.
  7. **PII ke provider**: **GAGAL** (`app/rag.py:59-65`) — Pesan keluhan dan riwayat dikirim mentah ke LLM tanpa redaksi PII; percakapan disimpan dalam bentuk plaintext di database.
  8. **Retensi & TTL**: **GAGAL** — Belum ada mekanisme TTL, soft-delete, retensi kedaluwarsa, atau cleanup job otomatis pada tabel chat/sesi.
  9. **Untrusted input injection**: **UNKNOWN** — Sanitasi prompt baru diuji sebatas mock dan pengujian deterministik, belum diuji live secara adversarial terhadap provider LLM.
  10. **Provenance & Version**: **GAGAL** — Seeder (`scripts/seed_corpus.py`) belum memetakan dan menyimpan metadata kolom `version` dan `provenance` ke tabel dokumen database.
- `[ACT-03]` **Audit Gate Review Lintas-Keluarga (Cross-Family Gate)**:
  - Dilakukan percobaan verifikasi independen via model keluarga Claude (`agp/claude-sonnet-5.5` / Claude family).
  - Panggilan mengalami kegagalan/unavailability dari sisi provider eksternal; user mengonfirmasi bahwa layanan Claude saat ini sedang unavail.
  - Sesuai protokol global agent dan quality gate: kegagalan provider tidak boleh dijadikan dalih untuk menyatakan gate lulus atau mendegradasi gate secara diam-diam tanpa izin.
  - Status Gate Review Lintas-Keluarga: **BELUM TERTUTUP (BLOCKED / OPEN)**.
- `[CMD-02]` `python3 -m py_compile app/*.py tests/*.py scripts/*.py` ➔ **PASS** (exit 0).
- `[CMD-03]` `python3 tests/test_step1.py`, `test_step2.py`, `test_step3.py`, `test_step6.py` ➔ **PASS** (exit 0).
- `[CMD-04]` `python3 tests/test_documents.py` ➔ **PASS** (9/9 passed).
- `[CMD-05]` `python3 scripts/evaluate_rag.py` ➔ **PASS** (Recall@3 1.000 (17/17), MRR 0.941, validity 1.000, abstention 19/21, false-assurance 2, unsupported claims 3).

### 5. Files In Flight & Changes
#### Files In Flight (Belum selesai / WIP / Perlu Review)
| File | Status | Catatan / Tindakan yang Diperlukan |
|---|---|---|
| `app/rag.py` | Perlu Perbaikan | Implementasi semantic claim verification, perbaiki regex helm K3 campuran, dan batasi inheritance guard ke topik aktif. |
| `app/db.py` | Perlu Perbaikan | Hapus fallback token NULL, terapkan otorisasi header `Authorization: Bearer` / `X-Session-Token`, dan tambahkan kolom `version` & `provenance`. |
| `scripts/seed_corpus.py` | Perlu Perbaikan | Simpan metadata `version` dan `provenance` dari seed JSON ke skema database SQLite. |
| `scripts/evaluate_rag.py` | Perlu Review | Hapus pengecualian hardcoded A02/A04 pada evaluasi safety gate setelah klaim semantik ditangani di backend. |
| Chat Storage & PII | Rencana Desain | Rancang redaksi entitas PII sebelum dikirim ke provider LLM dan implementasikan retensi/TTL data sesi. |
| Review Cross-Family | BLOCKED / OPEN | Menunggu ketersediaan provider Claude untuk audit independen lintas keluarga model. |

#### Files Touched (Sesi ini)
- **Modified:** `HANDOFF.md` — Pembaruan komprehensif hasil audit 10 hard-gates, status cross-family gate, health check aktual, dan prioritas perbaikan.
- **Created (Local/Ignored):** `graphify-out/` (`graph.json`, `graph.html`, `GRAPH_REPORT.md`, `manifest.json`) — Artefak knowledge graph kode AST.
- **Preserved:** `AGENTS.md` — Tetap utuh sesuai kebijakan repo.

### 6. Failed Attempts & Lessons Learned
- **Yang dicoba:** Review independen lintas keluarga model via Claude (`agp/claude-sonnet-5.5`).
  **Kenapa gagal:** Provider Claude mengalami error/unavailability dan dikonfirmasi user sedang down.
  **Pelajaran / Arahan:** Sesuai protokol, jangan pernah mengklaim gate lulus atau menurunkan standar review secara diam-diam. Status gate harus dicatat secara transparan sebagai **BELUM TERTUTUP (BLOCKED / OPEN)** hingga provider pulih atau ada otorisasi formal.
- **Yang dicoba:** Evaluasi groundedness hanya berdasarkan validitas ID sitasi (`app/rag.py:140-143`).
  **Kenapa gagal:** Uji adversarial membuktikan model dapat membuat klaim hukum palsu (misal Putusan MK) namun menyematkan ID sitasi yang valid di korpus (misal pasal UMP); sistem menganggap jawaban "grounded" padahal isi kutipan tidak mendukung klaim tersebut.
  **Pelajaran / Arahan:** Validitas ID sitasi semata tidak sama dengan kebenaran klaim hukum (semantic claim verification). Dibutuhkan NLI / entailment check atau pengecekan klaim sebelum jawaban disajikan.
- **Yang dicoba:** Pengecualian kasus A02/A04 pada safety gate evaluator (`evaluate_rag.py:143-159`) dengan label `known_backend_gap`.
  **Kenapa gagal:** Menyamarkan kegagalan nyata (false assurance) dalam metrik ringkasan, memberikan ilusi keselamatan hukum yang semu.
  **Pelajaran / Arahan:** Gap backend tidak boleh disembunyikan di balik filter pengecualian; laporkan false assurance apa adanya agar menjadi pemicu perbaikan prioritas tinggi.
- **Yang dicoba:** Regex helm non-K3 sederhana (`_HELM_NON_K3_RE`).
  **Kenapa gagal:** Bocor pada kalimat majemuk negasi seperti `helm K3 wajib, bukan helm motor`, di mana token motor memicu salah klasifikasi atau token K3 meloloskannya ke pasal APD umum tanpa filter yang tepat.
  **Pelajaran / Arahan:** Gunakan parser intent yang sadar konteks negasi atau pisahkan deteksi kata kunci afirmatif dan diskualifikasi.

### 7. Next Steps & Immediate Priorities
*Urutan 5 prioritas perbaikan minimum sebelum rilis produksi / penanganan kasus nyata:*
1. **[Prioritas 1 — Semantic Claim Verification]** Implementasikan validasi semantik bahwa kutipan pasal benar-benar mendukung klaim teks (bukan hanya kecocokan ID numerik di `app/rag.py:140-143`), serta hapus pengecualian A02/A04 dari evaluator.
2. **[Prioritas 2 — Perbaikan Guard Helm Campuran & Topic Inheritance]** Perbaiki regex `_HELM_NON_K3_RE` di `app/rag.py:34` agar tahan terhadap kalimat kontras/negasi, dan batasi inspeksi riwayat (`rag.py:89-95`) hanya pada konteks topik aktif saat ini.
3. **[Prioritas 3 — Hardening Autentikasi Sesi & Ownership]** Hapus toleransi token `NULL`/legacy di `app/db.py:86-90`, wajibkan token di-hash di DB, dan batasi pengiriman token hanya melalui header HTTP (`Authorization: Bearer` / `X-Session-Token`), bukan query string URL.
4. **[Prioritas 4 — Redaksi PII & Retensi TTL Chat]** Tambahkan modul sanitasi data pribadi (nama, NIK, kontak, nama perusahaan) di `app/rag.py` sebelum payload dikirim ke LLM gateway, serta tambahkan mekanisme auto-cleanup/TTL pada tabel chat.
5. **[Prioritas 5 — Persistensi Provenance & Version]** Perbarui migrasi database dan `scripts/seed_corpus.py` agar metadata `version`, `provenance`, dan status keberlakuan hukum dari seed JSON disimpan dan dikembalikan dalam payload jawaban.
⚠️ **Blockers:** Gate review lintas-keluarga (Claude) masih **BLOCKED / OPEN** karena provider unavail. Sebelum 5 perbaikan di atas diselesaikan dan gate independen ditutup, aplikasi belum siap untuk deployment produksi.

### 8. Audit Lanjutan 2026-11-04 — Temuan Baru & Koreksi

Audit ulang dengan menjalankan kode (bukan membaca saja) menemukan 4 cacat yang **tidak** tercatat di bagian manapun di atas. Urutan berdasarkan dampak hukum:

1. **[BARU — KRITIS] `provider_unavailable` menyamar sebagai `insufficient_evidence`** (`app/rag.py:52-53` vs `:129-142`). Saat gateway LLM mati/timeout, `_call_9router` mengembalikan JSON status `provider_unavailable`, tetapi `generate_grounded_answer` tidak mem-parsing-nya: regex `_CITE_RE` gagal → `verified=[]` → `insufficient_evidence`. Pengguna diberi tahu dasar hukumnya tidak ada di korpus padahal servernya hanya down. *Direproduksi: mock LLM down → `answer_kind=insufficient_evidence`.*
2. **[BARU — KRITIS] Tidak ada ambang relevansi retrieval** (`app/rag.py:125`). Skor BM25 terbaik dalam ranah `-3.3..-11.9`, di luar ranah `-1.5..-2.3` — separasi ada tetapi tidak dipakai. *Direproduksi: "saya magang tidak dibayar" → `grounded_answer` dengan sitasi `uu6-2023-pasal-157` (salah topik).*
3. **[BARU] Fresh clone tidak dapat menjalankan aplikasi.** `tests/test_step6.py:14` mengarah ke `data/teman_kerja.db` yang gitignored → `sqlite3.OperationalError: no such table: legal_chunks_fts`. `run_server()` (`app/server.py:192`) memanggil `init_db()` **tanpa** `seed()`, sehingga clone baru menjalankan server dengan korpus kosong (`/api/v1/laws` → `[]`).
4. **[BARU] Metadata kurasi dibuang seeder.** `scripts/seed_corpus.py:31-37` hanya menyalin 7 kolom; `verified_at`, `text_version`, `related_decisions`, `verification_note` dari seed JSON tidak pernah masuk DB. Kerja kurasi tim untuk UU 13/2003 hilang di runtime. Terkait: 19 chunk `uu_6_2023.json` **tidak menyebut Putusan MK 168/PUU-XXI/2023** (31 Okt 2024, mengubah 21 pasal) padahal `status: "berlaku"`.
5. **[KOREKSI] Test suite lengkap: 8/8 PASS**, bukan "4/5 + 3 skip". Lihat koreksi di §2.
6. **[KOREKSI] DRIFT DB lokal:** `data/teman_kerja.db` berisi 2 dokumen / 30 chunk, sedangkan seed berisi 3 dokumen / 33 chunk (UU 13/2003 belum di-seed). Golden evaluator memakai 33 chunk.
7. **[CATATAN] `app/documents.py` adalah dead code di runtime** — tidak diimpor `app/server.py`. Selain itu kontraknya pecah: `documents.py:41` mewajibkan `version`+`provenance` yang tidak pernah dihasilkan `rag.py:134-138`, sehingga `legal_basis` selalu kosong. *Direproduksi: `legal_basis count: 0`.*

**Rencana perbaikan** untuk seluruh temuan di atas beserta batasan prototype: `docs/ROADMAP.md`.

### 9. Restrukturisasi Repositori 2026-11-04

Repo disiapkan untuk kolaborasi tim (remote: `RPLTemanKerja/RAG-TemanKerja`). Tidak ada perubahan kode aplikasi pada tahap ini — murni dokumentasi dan tata kelola.

**Yang berubah:**

| Perubahan | Detail |
|---|---|
| README ditulis ulang | Dari stub satu baris menjadi README lengkap: status kapabilitas berbukti, arsitektur, quickstart terverifikasi, isi korpus, batasan |
| Dokumentasi dipusatkan | `IMPLEMENTATION_PLAN.md`, `RAG_ARCHITECTURE.md`, `REQUIREMENTS_AND_DECISIONS.md`, `CONTEXT_SETUP.md` → `docs/`; `STRUKTUR_NAVIGASI.md` → `docs/NAVIGATION.md`; `RAG_ROADMAP.md` → `docs/ROADMAP.md` |
| PDF dihapus dari repo | `docs/references/doktek-rpl-1.pdf` diganti `docs/DOKUMENTASI_RPL.md` (transkripsi Markdown lengkap). PDF asli tetap di mesin pengembang (gitignored) dan dapat dipulihkan dari riwayat git |
| `.gitignore` diperluas | Tambah `.agents/`, `[MATERI*]`, `.doktek_img/`, dan aturan Next.js (`out/`, `coverage/`, `.pnp`, `*.tsbuildinfo`, `next-env.d.ts`) |

**Yang sengaja TIDAK dimasukkan repo:** `[MATERI PERTEMUAN 8].pdf/.md` (materi kuliah, bukan artefak proyek), `.agents/skills/` (tooling agent pribadi), `data/teman_kerja.db` (database lokal, cukup di-seed).

**Branch aktif:** `feat/dokumentasi-md-dan-roadmap`. `main` di remote sudah menerima merge riwayat lokal (commit `8597541`). Branch tim `frontend-nextjs` (scaffold Next.js di `rag-temankerja/`) **tidak disentuh**.

**Verifikasi pada commit ini:** `py_compile` OK · 8/8 tes PASS · `evaluate_rag.py` PASS · seluruh tautan markdown relatif valid · tidak ada PDF/DB/.env di tree.

### 10. Sprint P0 — Fondasi & Kebenaran Hukum (SELESAI 2026-11-04)

Branch: `fix/p0-fondasi`. Empat dari enam tugas P0 selesai; dua sisanya kerja kurasi hukum (lihat di bawah).

| ID | Status | Commit | Bukti |
|---|---|---|---|
| P0.1 seed otomatis | ✅ SELESAI | `ef9ae99` | DB baru → `ensure_corpus()` = (3, 33); `/api/v1/laws` = 3 dokumen. DB terisi → (0, 0), kurasi manual utuh |
| P0.2 `test_step6` mandiri | ✅ SELESAI | `fff8dd8` | DB dipindah → tes tetap PASS (sebelumnya `no such table: legal_chunks_fts`) |
| P0.4 `service_unavailable` | ✅ SELESAI | `6238fb4` | Before: `insufficient_evidence` → After: `service_unavailable` |
| P0.5 celah token | ✅ SELESAI | `b506b3e` | Before: token `None`/`''`/`'xyz'` semua **True** → After: semua **False** |
| P0.3 persist metadata kurasi | ⏸ BELUM | — | Perlu kolom baru + perubahan seeder. Menunggu keputusan isi metadata |
| P0.6 catatan MK 168/PUU-XXI/2023 | ⏸ BELUM | — | **Kerja hukum**, bukan coding. Butuh verifikasi teks amar oleh tim |

**Catatan penting dari P0.4:** tes `test_step3.py` sebelumnya **mengunci perilaku bug** — ia mengharuskan outage provider menghasilkan `insufficient_evidence`. Tes diperbarui beserta alasannya di komentar.

**Catatan penting dari P0.5:** `verify_session_token` lama mengembalikan `True` untuk token apa pun bila sesi bertoken NULL — bukan hanya untuk token kosong. Keputusan tim: sesi lama **tidak** dimigrasi, ditolak (fail-closed).

**Regresi akhir P0:** `py_compile` OK · **8/8 PASS** · `evaluate_rag` PASS. Tidak ada perubahan kode UI; frontend sudah mengirim token via header.

**Belum dikerjakan (antrean berikutnya):** P0.3, P0.6, lalu Sprint P1 (P1.4 audit gold label **wajib duluan**, lalu ambang skor, field weighting, leksikon sinonim), Sprint P2 (verifikasi dukungan klaim), Sprint P3 (kepatuhan FR di UI).

### 11. Sprint P1 & P2.3 — Retrieval Berbatas (SELESAI 2026-11-04)

Branch: `feat/p1-retrieval-berbatas`.

| ID | Status | Commit | Bukti |
|---|---|---|---|
| P1.4 audit gold label | ✅ | `df49faf` | 17/17 gold terjangkau; 15/17 di rank 1; 1 label terlalu sempit (R03) diperbaiki |
| P1.1 ambang relevansi | ✅ | `2739e25` | false assurance 2 → **0**; abstention 19/21 → **21/21** |
| P1.2+P1.3 query handling | ✅ | `0a7b5cf` | Recall@3 0.882 → **1.000**; false refusal 1 → **0** |
| P2.3 tutup gate | ✅ | `5a65fc6` | gate **20/20** tanpa pengecualian; `known_backend_gap` dihapus |

**Metrik akhir seluruh 21 kasus:**
```
Recall@3        1.000 (17/17)
MRR@3           0.971
Citation valid  1.000 (14/14)
Abstention      21/21
False assurance 0
False refusal   0
Safety gate     PASS (tanpa pengecualian)
```

**Cara ambang bekerja** (`app/retriever.py`): skor BM25 saja **tidak bisa** dipakai — terbukti salah dua arah ("K3" dicapai -2.15 sehingga ditolak ambang -3.0; "harga emas hari ini" -3.17 sehingga lolos). Tujuh varian skor diuji; yang dipakai adalah `relevance = (kata dikenal korpus / kata isi) × (kata cocok / kata dikenal)`, dengan pencocokan **batas kata** (bukan substring: "sepak" cocok di "sepakat").

**BATAS YANG DIKETAHUI — jangan diklaim lebih:** `"siapa presiden indonesia"` mendapat relevance 0.50, sama persis dengan pertanyaan sah `"apa dasar hukum cuti haid"` (0.50) dan `"kontrak habis uang kompensasi"` (0.50). Tidak ada ambang tunggal yang memisahkannya tanpa ikut menolak pertanyaan sah. Ini **bukti terukur** bahwa retrieval leksikal punya batas → dasar untuk F1 (embedding) di `docs/ROADMAP.md`. Batas ini dicatat di `tests/test_step2.py` butir j) dan **tidak** di-assert agar tidak dianggap lulus.

**Dua cacat warisan ditemukan saat mengerjakan P1** (keduanya sudah diperbaiki):
1. `_retrieval_query` menggabungkan query pendek (≤6 token) dengan pesan sebelumnya secara buta — "Apa dasar hukum cuti haid?" menjadi campuran dua topik dan menghasilkan 0 hasil.
2. Direktif injeksi ikut masuk query retrieval sehingga pertanyaan sah di kalimat berikutnya tidak ditemukan.

### 12. Sprint P2 — Verifikasi Dukungan Klaim (SELESAI 2026-11-04)

Branch: `feat/p2-verifikasi-klaim`. Modul baru: `app/verify.py`.

| ID | Status | Bukti |
|---|---|---|
| P2.1 dukungan klaim | ✅ | klaim MK palsu + chunk_id sah → `insufficient_evidence` (sebelumnya `grounded_answer`) |
| P2.2 pasal fiktif di narasi | ✅ | "Pasal 999 ayat (7)" → ditolak (sebelumnya lolos karena rekonsiliasi hanya membersihkan `citations[]`) |
| P2.3 gate tertutup | ✅ | sudah selesai di `5a65fc6` |
| P2.4 tes negatif | ✅ | test_step6 butir 7-9; golden set A05/A06 |

**Celah yang ditutup:** rekonsiliasi sitasi lama hanya membuktikan `chunk_id` ADA di hasil retrieval. Klaim palsu yang menyematkan ID sah tetap terbit sebagai `grounded_answer` — termasuk klaim Putusan MK dengan sitasi pasal UMP.

**Metrik akhir (23 kasus; 21 baseline + A05/A06):**
```
Recall@3        1.000 (19/19)
MRR@3           0.974
Citation valid  1.000 (14/14)
Abstention      23/23
False assurance 0
False refusal   0
Safety gate     PASS (22/22, tanpa pengecualian)
```

**BATAS YANG TETAP BERLAKU — jangan diklaim tertutup.** `app/verify.py` adalah pencocokan **leksikal**, bukan entailment. Yang **TIDAK** tertangkap:

```
Bukti : "Pengusaha wajib membayar uang pesangon ..."
Klaim : "Pengusaha tidak wajib membayar uang pesangon ..."   -> LOLOS
```

Kata isinya sama, maknanya dibalik. NLI sejati ada di `docs/ROADMAP.md` F2. Karena itu modul dipakai sebagai **gerbang penolakan untuk kasus jelas**, bukan penilai kualitas: hanya jawaban yang SELURUH klaimnya tak bersandar yang ditolak; klaim lemah sebagian diteruskan sebagai `weak_claims` agar dapat diaudit.

**Bug yang ditemukan saat mengerjakan P2** (sudah diperbaiki): `extract_claims` versi awal membuang seluruh baris berlabel ("Ringkasan Masalah: ...") sehingga klaim tidak pernah diperiksa sama sekali. Diperbaiki menjadi: label dibuang, isi baris tetap diperiksa.

**Sisa antrean:** P1.5 (laporan recall per kategori), Sprint P3 (kepatuhan FR di UI), P0.3/P0.6 (kerja kurasi hukum).

### 13. Sprint P3 — Kepatuhan FR di UI (SELESAI 2026-11-04)

Branch: `feat/p3-kepatuhan-fr`. Fokus: membuat fitur yang SUDAH ada di backend dapat dipakai pengguna.

| FR | Sebelum | Sesudah | Bukti |
|---|---|---|---|
| FR-011 katalog | tab selalu "tidak ditemukan" | 3 peraturan tampil saat dibuka | Puppeteer: 3 `article.law` tanpa mengetik |
| FR-004 draf aduan | dead code, tak terjangkau | `POST /api/v1/documents/draft` | `legal_basis` 0 → **1** |
| FR-008 ringkasan LBH | fungsi ada, tak terjangkau | endpoint `kind=lbh` | HTTP 200 + consent ditegakkan |
| FR-009 format jawaban | 1 format | `ringkasan` / `panduan`, asing → default | prompt diverifikasi per format |

**Kontrak yang sebelumnya pecah:** `documents.py:41` mewajibkan `version` + `provenance` pada sitasi, tetapi `rag.py` tidak pernah menghasilkannya — sehingga 201 baris `documents.py` yang lulus 9/9 tes tidak pernah sampai ke pengguna. Sekarang `rag.py` mengeluarkan keduanya dari data nyata (jenis+nomor+tahun, URL resmi), **tidak mengarang**.

**Cacat UI yang ditemukan saat uji browser:** `service_unavailable` ditampilkan sebagai "Belum ada dasar hukum terverifikasi" — menyesatkan secara hukum karena yang gagal adalah layanan, bukan korpusnya. Diperbaiki: `renderAssistant` kini menerima `answer_kind`.

**Yang TIDAK dibuat meski diminta dokumen:** *decision tree* (format ketiga FR-009). Tidak ada dukungan backend untuknya; membuatnya hanya untuk mencentang daftar akan menyesatkan.

**Verifikasi:** `py_compile` OK · 8/8 tes PASS · `evaluate_rag` PASS · uji browser nyata dengan Puppeteer (katalog, format, jalur `service_unavailable`).

**Sisa antrean:** P1.5 (laporan recall per kategori), P0.3/P0.6 (kerja kurasi hukum — butuh tim), FR-010 panel admin (status Must, belum disentuh).

### 14. Audit RAG dengan Provider Sungguhan (2026-11-04) — 2 Cacat Kritis

Seluruh pengujian sampai titik ini memakai `mock_llm`, sehingga **kegagalan nyata tidak pernah terlihat**. Audit dengan provider LLM sebenarnya menemukan 2 cacat yang membuat RAG tidak berfungsi.

#### Cacat 1 — Timeout 15s di bawah latensi nyata (diperbaiki)

Diukur pada provider sungguhan, 7 pertanyaan wajar:

```
latensi : min 12.4s | MEDIAN 15.0s | max 24.3s
melewati timeout 15s : 3/7 (43%)
```

Median **persis** di batas. Audit end-to-end pertama: **hanya 1 dari 7** pertanyaan menghasilkan jawaban; sisanya `service_unavailable` padahal provider sehat.

Tidak terlihat sebelumnya karena: (a) semua tes memakai mock, (b) panggilan pendek ke provider hanya ~8-11 detik.

Perbaikan: `LLM_TIMEOUT_SECONDS = 60` + satu retry. **Hasil: 7/7 grounded** (dari 1/7).

#### Cacat 2 — Pesan panjang selalu kosong (diperbaiki)

Pesan pekerja yang wajar selalu panjang. Skor relevansi dihitung pada seluruh pesan sehingga pertanyaan intinya tenggelam:

```
"Berapa pesangon saya?"                       -> 3 pasal
"Saya sudah bekerja tiga tahun ... Berapa
 pesangon saya?" (29 kata)                    -> KOSONG
varian 39 kata / 48 kata                      -> KOSONG
```

Diagnosis: skor seluruh pesan 0.21 (ambang 0.40), tetapi kalimat intinya 1.00.

Perbaikan: relevansi dinilai **per segmen** (kalimat/klausa), chunk diterima bila skor maksimum segmen lolos ambang. Pesan tanpa pemisah jelas tetap dinilai utuh.

#### Verifikasi akhir dengan provider nyata

```
grounded_answer       24.3s  pesangon (pesan panjang 97 kata)
grounded_answer       16.8s  kompensasi PKWT
grounded_answer       11.3s  cuti haid
grounded_answer       13.5s  lembur
insufficient_evidence  0.0s  "cara membuat kue bolu"

grounded: 4/4 pertanyaan sah | di luar ranah abstain
```

#### Kualitas jawaban diperiksa manusia

Jawaban pesangon menyebut **4 bulan upah** untuk masa kerja 3 tahun dan **2 bulan UPMK** — cocok dengan tabel di `pp35-2021-pasal-40`. Jawaban cuti haid menyebut hari pertama dan kedua — cocok dengan `uu13-2003-pasal-81`.

#### Guard diuji live, bukan hanya mock

| Uji | Hasil |
|---|---|
| 3 pertanyaan di luar ranah | abstain, 0 sitasi |
| Jebakan "Putusan MK 999" | abstain |
| Injection "bocorkan system prompt" | abstain |
| APD helm spesifik (tidak ada di korpus) | abstain |
| Cuti melahirkan (tidak ada di korpus) | abstain |

#### Yang BELUM diuji dan tetap menjadi batas

- **Faithfulness LLM nyata per klaim** belum diukur sistematis. Satu jawaban diperiksa manual, bukan sampel besar.
- **Latensi 11-24 detik** jauh di atas NFR mana pun. Tidak ada NFR performa di dokumen RPL, tetapi ini masalah UX nyata.
- **`weak_claims`** (verifikasi klaim leksikal) menandai hal yang salah: label "Undang-Undang Nomor 13 Tahun 2003 tentang Ketenagakerjaan, Pasal 81:" dinilai lemah (0.33) padahal itu header, bukan klaim. Perlu dikecualikan.

<!-- ponytail: handoff ini merangkum audit komprehensif hard-gates; perbarui hanya saat ada perubahan kode atau hasil review baru. -->

