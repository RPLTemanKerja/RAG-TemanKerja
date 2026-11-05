# HANDOFF: RAG Teman Kerja — Audit Menyeluruh, Perbaikan 5 Tahap, Siap Demo Prototipe
> Terakhir diperbarui: 2026-11-05 10:35 | Branch: `fix/rag-live-gagal` | Commit: `2dbd1f1` (working tree clean)

### 1. Goal & Definition of Done
- **Goal:** Audit menyeluruh sistem backend + RAG terhadap standar skill `rag-architect`, lalu perbaiki temuan yang berdampak hukum. Sebelum sesi ini, seluruh pengujian memakai `mock_llm` sehingga kegagalan nyata tidak pernah terlihat.
- **Definition of Done (DoD):**
  - [x] Audit lengkap: 15 temuan RAG (K-1..K-15) + 13 temuan backend (B-1..B-13), semua dibuktikan dengan eksekusi
  - [x] Reviewer independen lintas keluarga model (Gemini 4 Argon); setiap klaimnya diverifikasi ulang
  - [x] Rencana perbaikan 5 tahap, tiap butir punya kriteria lulus yang bisa gagal
  - [x] **Tahap 0** — alat ukur jujur (dev/holdout, 40 kasus, evaluator nyata terpisah)
  - [x] **Tahap 1** — A1–A4: tutup 5 jalur penerbitan pernyataan hukum keliru
  - [x] **Tahap 2** — B1–B8: perbaiki retrieval, injeksi, multi-turn, batas
  - [x] **Tahap 3** — C4–C8: observability, trigger FTS, format, DB parsial, CI
  - [x] A-1 (regresi UI), B-8, B-9, B-10, UI-1, LI.1–LI.4
  - [x] UI-2 indikator progres (keputusan D-3)
  - [x] Uji end-to-end dengan provider NYATA: 5/5 benar
  - [ ] PR #6 belum di-merge
  - [ ] O1–O6 optimasi latensi — **sengaja DITUNDA** (lihat §7)
  - [ ] D-2/D-4/D-5 — butuh keputusan tim (bukan coding)

### 2. Current State
- **Status Proyek:** **Siap demo sebagai prototipe penelitian.** Menjawab benar saat bukti ada, abstain saat tidak, menolak angka/peraturan karangan.
- **Git State:** Clean. Branch `fix/rag-live-gagal`, **7 commit** di atas `0c5fc68`, semuanya sudah di-commit, belum di-push.
- **Health Check (dijalankan pada commit ini):**
  - `py_compile app/*.py tests/*.py scripts/*.py` → **PASS**
  - Tests: **14/14 PASS** (test_step1..13 + test_documents)
  - Gate (holdout): Recall@3 **1.000** (6/6) · MRR **1.000** · Citation validity **1.000** (5/5) · Abstention **8/8** · False refusal **0** · False assurance **0** · Retrieval bocor **0** · Safety gate **PASS**
  - Dev set: Recall@3 **0.880** (22/25) · Abstention **32/32** · False refusal **0**
  - Provider nyata: **5/5** pertanyaan uji benar (pesangon, kompensasi PKWT, UMP, cuti haid, luar ranah)
  - CI: `.github/workflows/ci.yml` ada, mencakup seluruh 14 tes
  - DB lokal: 3 dokumen / 33 chunk (drift 2/30 sudah diperbaiki otomatis oleh C7)

**Metrik perjalanan dev sepanjang sesi:** Recall@3 `0.596 → 0.731 → 0.808 → 0.880`; abstention `21/32 → 32/32`.

### 3. How to Run & Environment Setup (Reproducibility)
- **Prerequisites:** Python 3.11+ (diuji 3.14), SQLite dengan FTS5, gateway LLM via CLI `nine-api` di `PATH`. **Tidak ada dependensi pihak ketiga.**
- **Seed korpus:** `python3 scripts/seed_corpus.py` — opsional; `run_server()` memanggil `ensure_corpus()` otomatis (termasuk memperbaiki DB **parsial**, bukan hanya kosong).
- **Start server:** `python3 app/server.py` (port 8000)
- **Run tests:**
  ```bash
  python3 -m py_compile app/*.py tests/*.py scripts/*.py
  for t in tests/test_step{1,2,3,4,5,6,7,8,9,10,11,12,13}.py tests/test_documents.py; do python3 "$t"; done
  python3 scripts/evaluate_rag.py          # GATE: hanya holdout (dibekukan sha256)
  python3 scripts/evaluate_rag.py --dev    # laporan dev (untuk tuning, bukan gate)
  ```
- **Smoke test provider nyata (WAJIB sebelum demo):**
  ```bash
  curl -s http://127.0.0.1:8000/api/v1/health
  curl -s -X POST http://127.0.0.1:8000/api/v1/chat \
    -H 'Content-Type: application/json' \
    -d '{"message":"Berapa pesangon saya? Saya sudah bekerja 3 tahun PKWTT dan di-PHK sepihak."}'
  # Ekspektasi: answer_kind=grounded_answer, cites pasal-40 + uu6-156 + pp35-43, ~24 detik
  ```
- **Evaluasi perilaku dengan provider nyata (opt-in, memakai kuota ~15 s/sampel):**
  ```bash
  LIVE=1 python3 scripts/evaluate_live_rag.py --n 10
  ```
- **Env var:** `TEMAN_KERJA_MODEL` (default `ag/gemini-3.8-flash-high`), `TEMAN_KERJA_DEBUG` (log level DEBUG)

### 4. Agent Activity & Command Log (High-Signal Audit Trail)
- `[ACT-01]` **Audit menyeluruh** terhadap standar `rag-architect`: 7 file app, 8 tes, evaluator, seeder. Ditemukan 15 temuan RAG + 13 backend.
- `[CMD-01]` `python3 .audit/... (uji angka karangan)` ➔ **FAIL**: `"4 bulan upah"` dan `"40 bulan upah"` menghasilkan peringatan **identik** (0).
- `[ACT-02]` **Akar masalah K-1 ditemukan**: `app/verify.py:57` `len(token) > 2` membuang semua angka 1–2 digit.
- `[CMD-02]` `(uji ayat sah)` ➔ **FAIL**: `"Pasal 40 ayat (2)"` yang SAH ditolak; 28/33 chunk menyimpan ayat di kolom `paragraph` yang tidak dipakai `evidence_texts`.
- `[CMD-03]` `(uji UU fiktif)` ➔ **FAIL**: `"UU Nomor 999 Tahun 2099"` lolos sebagai `grounded_answer`.
- `[ACT-03]` **Reviewer independen** Gemini 4 Argon. Dua koreksinya atas draf audit saya terbukti benar: `k` di fixture seragam 3, dan `uu13-2003-pasal-81` adalah cuti **haid** bukan cuti tahunan.
- `[ACT-04]` **Tahap 0**: split dev(32)/holdout(8) dengan `content_sha256`; 17 regression guard yang terbukti gagal sebelum perbaikan.
- `[CMD-04]` `(uji holdout diubah)` ➔ **PASS**: exit 1, guard bekerja. `(uji dev diubah)` ➔ gate tetap identik.
- `[ACT-05]` **Tahap 1 (A1–A4)**: verifikasi pasangan (angka,satuan), identitas peraturan, `paragraph` sebagai bukti, gerbang klaim per kalimat, rekonsiliasi sitasi draf.
- `[CMD-05]` `(uji A1–A4)` ➔ **PASS**: 16 asersi di `test_step8.py`.
- `[ACT-06]` **Tahap 2 (B1–B8)**: stemming sebelum FTS, kandidat lebar→saring→potong, `DOMAIN_GENERIC`, status hukum, delimitasi `<korpus>`, multi-turn, guard klarifikasi, batas pesan/konkurensi.
- `[CMD-06]` `(12 request paralel, batas 4)` ➔ **PASS**: 4×200, 8×503, 0 menggantung.
- `[ACT-07]` **Tahap 3 (C4–C8)**: log JSON per request, trigger FTS, `format_missing`, `corpus_gaps`, CI.
- `[CMD-07]` `(C7 pada DB lokal nyata)` ➔ **PASS**: 2 dok/30 chunk → 3 dok/33 chunk; `"apa dasar hukum cuti haid"` dari `[]` → `['uu13-2003-pasal-81']`.
- `[ACT-08]` **Audit ulang pasca-Tahap 3 menemukan regresi saya sendiri (A-1)**: UI hanya special-case `service_unavailable`, sehingga `ungrounded_generation` menampilkan "Belum ada dasar hukum terverifikasi" — kebalikan dari yang backend katakan.
- `[CMD-08]` `(Puppeteer, provider nyata)` ➔ **FAIL**: pesangon `ungrounded_generation`, kompensasi `ungrounded_generation` — padahal jawabannya BENAR.
- `[ACT-09]` **3 bug hanya-terlihat-pada-provider-nyata diperbaiki (LI.1–LI.4)**: angka dengan ejaan `"0,5 (nol koma lima) kali"`, fakta pengguna dianggap klaim hukum, judul & saran dinilai klaim, penomoran yatim.
- `[CMD-09]` `(uji ulang provider nyata)` ➔ **PASS**: 5/5 benar, pesangon `grounded_answer` 0 klaim dibuang.
- `[ACT-10]` **UI-2 indikator progres** berbasis waktu (5 tahap, 0–22 s), `role=status`, hormati `prefers-reduced-motion`.
- `[CMD-10]` `(Puppeteer, provider nyata)` ➔ **PASS**: label berganti 2 tahap, timer `· 20s`, titik animasi aktif (opacity 0.81).

### 5. Files In Flight & Changes
#### Files In Flight (Belum selesai / Perlu Review)
| File | Status | Catatan / Tindakan yang Diperlukan |
|---|---|---|
| PR #6 `fix/rag-live-gagal` | OPEN | 7 commit baru belum di-push. Perlu review + merge. |
| `docs/RENCANA_PERBAIKAN.md` | Perlu keputusan tim | §6.3: D-2 (kurasi hukum), D-4 (angka batas), D-5 (retensi PII) masih `OPEN`. |
| Latensi 11–29 s | Diterima (D-3) | O1–O6 ditunda dengan pemicu buka kembali tercatat di §9. |

#### Files Touched (akumulasi sesi)
- **Created:** `docs/AUDIT_RAG_2026-11-05.md`, `docs/RENCANA_PERBAIKAN.md`, `scripts/evaluate_live_rag.py`, `tests/fixtures/golden_dev.json`, `tests/fixtures/golden_holdout.json`, `tests/fixtures/archive/`, `.github/workflows/ci.yml`, `tests/test_step8.py`–`test_step13.py`
- **Modified:** `app/verify.py` (+angka/peraturan/heading/saran), `app/rag.py` (+A1–A6, B1–B10, C6, indikator), `app/retriever.py` (+stemming, pool, DOMAIN_GENERIC, status), `app/server.py` (+log, rekonsiliasi, transaksi, batas), `app/db.py` (+kolom, trigger), `app/static/index.html` (+answer_kind, metadata, progres), `scripts/evaluate_rag.py` (split + retrieval_leaks), `scripts/seed_corpus.py` (trigger-safe), `tests/test_step3.py`, `tests/test_step6.py`
- **Archived:** `tests/fixtures/golden_rag.json` → `tests/fixtures/archive/golden_rag_pre_split.json`

### 6. Failed Attempts & Lessons Learned
- **Yang dicoba:** Sepuluh+ skrip tes + gate PASS sebagai bukti RAG layak demo.
  **Kenapa gagal:** Semua memakai `mock_llm`. Uji provider nyata menemukan **5/5 pertanyaan gagal** pada satu titik — termasuk pertanyaan pesangon yang paling penting.
  **Pelajaran:** **Wajib uji provider nyata sebelum demo.** Pelajaran ini sudah tercatat sekali di sesi sebelumnya dan terulang lagi di lapisan berbeda.

- **Yang dicoba:** Verifikasi angka dengan memeriksa "angka ada di bukti".
  **Kenapa gagal:** Isi tabel pasal 40 memuat angka 1..24, jadi `"8 bulan"` lolos padahal untuk 3 tahun itu salah.
  **Pelajaran:** Bandingkan **pasangan (angka, satuan)**. Batas yang tetap ada: `"3 tahun → 8 bulan"` masih lolos (butuh NLI, F2).

- **Yang dicoba:** Menolak seluruh jawaban bila satu angka tidak ada di bukti.
  **Kenapa gagal:** Over-reject ekstrem. `"Saya PKWT 2 tahun"` → model menulis `"masa kerja 2 tahun"`, dan angka itu **tidak akan pernah** ada di teks pasal karena ia fakta pengguna, bukan kutipan.
  **Pelajaran:** Hanya angka **NOMINAL** (setelah `sebesar`/`dibayarkan`) yang dituntut ada di bukti.

- **Yang dicoba:** Fallback ke kata yang dikenal korpus saat semua kata pembeda asing.
  **Kenapa gagal:** Membuka kembali kebocoran B3 — `"Saya buruh pabrik, berapa harga bitcoin sekarang?"` kembali 3 hasil. Tidak ada sinyal yang membedakan `shift/aturan` (topik ADA di korpus) dari `bitcoin/kue` (topik TIDAK ada).
  **Pelajaran:** Dibatalkan. Batas ini dikunci sebagai asersi non-blocking, bukan disembunyikan.

- **Yang dicoba:** Bonus skor riwayat (+0.05) untuk multi-turn.
  **Kenapa gagal:** Skor relevansi bersifat biner (banyak kandidat 1.0), bonus sekecil itu tidak pernah mengubah urutan.
  **Pelajaran:** Pakai penalti dukungan + aturan `_is_topic_thin`.

- **Yang dicoba:** Mengganti nama `evaluate_rag.py` → `evaluate_contract.py` via `git mv`.
  **Kenapa gagal:** `git mv` mengembalikan isi dari index karena rewrite belum di-commit — **seluruh rewrite hilang**. Juga memutus perintah yang terdokumentasi di HANDOFF/AGENTS/README.
  **Pelajaran:** Jangan `git mv` file yang belum di-commit. Ganti isi/label, bukan nama file.

- **Yang dicoba:** Mempercayai hasil inspeksi `grep` sebagai bukti UI bekerja.
  **Kenapa gagal:** Ditemukan kemudian bahwa `citation-status` **tanpa CSS**, dan klaim palsu bisa lolos ke UI.
  **Pelajaran:** UI wajib diuji di browser nyata (Puppeteer), bukan hanya grep atau harness DOM.

- **Yang dicoba:** Menilai seluruh baris jawaban sebagai klaim hukum.
  **Kenapa gagal:** Judul (`**Pahami Komponen Hak**`), saran (`Mintalah surat PHK`), langkah (`Periksa slip gaji`) ditandai klaim lemah → **7–8 kalimat dibuang** dari jawaban nyata yang baik.
  **Pelajaran:** Judul, penomoran, dan saran praktis bukan klaim; lewati, jangan nilai.

### 7. Next Steps & Immediate Priorities
1. **Push + buka/refresh PR #6** (`fix/rag-live-gagal`) — 7 commit belum di-push:
   `519a31f` docs audit+rencana · `01f136d` split fixture · `d5cd10f` A1–A4+B1–B8 · `8d72e06` C4–C8 · `94c70e3` A-1/B-8/B-9/B-10/UI-1 · `247042a` LI.1–LI.4 · `2dbd1f1` UI-2
2. **Keputusan tim D-2** — kurasi hukum: persist `verified_at`/`text_version`/`related_decisions` dan catatan Putusan MK 168/PUU-XXI/2023 pada 19 chunk UU 6/2023. Tanpa ini, filter status (B4) menegakkan data yang belum benar.
3. **Keputusan tim D-4** — angka batas `MAX_MESSAGE_CHARS=4000` dan `MAX_CONCURRENT_LLM=4` saat ini pilihan prototipe, bukan requirement.
4. **Keputusan tim D-5** — retensi/PII: pesan berisi NIK/alamat disimpan tanpa TTL.
5. **Pertimbangkan B-6**: `corpus_vocabulary()` O(n) per kueri sebaiknya **dihapus**, bukan dioptimasi — K-13 membuktikan ia tidak berpengaruh pada skor karena `len(known)` saling menghilangkan secara aljabar.
6. **FR-010 panel admin** — status Must, kini terpenuhi lewat seeding CLI. Panel web butuh auth admin (D-1).
7. **B-5 CORS `*`** — butuh keputusan origin frontend.
8. **B-1 rate limit per IP** — konkurensi sudah dibatasi; rate limit butuh angka dari tim.

⚠️ **Blockers:**
- **D-2** butuh verifikasi teks amar putusan oleh anggota tim (kerja hukum, bukan coding).
- **D-1 lanjutan (panel admin)** butuh keputusan auth admin — belum ada auth apa pun di sistem.
- **Batasan teknis yang TIDAK bisa diselesaikan tanpa arah baru:** pemetaan baris tabel (`3 tahun → 8 bulan`), negasi terbalik (`tidak wajib`), dan kueri awam dengan kata asing (`shift`, `aturan`). Ketiganya butuh embedding/NLI (ROADMAP F1/F2) dan sudah dikunci sebagai asersi non-blocking di `test_step9`/`test_step10`.

---

## Riwayat Sesi (arsip kronologis, jangan dihapus)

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
<!-- ponytail: handoff ini merangkum audit RAG dan perbaikan berurutan; perbarui hanya saat ada keputusan atau progres nyata. -->

### 15. Audit `rag-architect` Menyeluruh & Perbaikan 5 Tahap (2026-11-05)

Sesi terpanjang proyek ini. Dimulai dari permintaan audit menyeluruh terhadap standar skill `rag-architect`, berakhir dengan sistem yang layak didemokan sebagai prototipe penelitian.

#### Verdict per fase standar (kondisi AWAL, sebelum perbaikan)

| Fase | Status awal | Bukti |
|---|---|---|
| F0 Intake | ⚠️ Sebagian | `RAG_ARCHITECTURE.md` mendeskripsikan PostgreSQL/pgvector yang tidak ada di kode |
| F1 Baseline (gate) | ❌ Gagal | Eval set 23 (<30); `k=3` tanpa sapuan; faithfulness tidak terukur |
| F2 Pipeline (gate) | ✅ Lulus | `ROADMAP.md:9-56` punya justifikasi terukur |
| F3 Index | ❌ Gagal | Tanpa trigger FTS; `status` tak difilter; metadata kurasi dibuang |
| F4 Retrieval/generation | ❌ Gagal | `LIMIT` sebelum gate; infleksi gagal; angka karangan lolos |
| F5 Evaluasi (gate) | ❌ Gagal | Faithfulness sirkular: 18/18 klaim audit verbatim dari `mock_answer` |
| F6 Pengerasan | ⚠️ Sebagian | Injeksi korpus terbuka; injeksi user tetap ke LLM |
| F7 Operasi | ❌ Tidak ada | Log mati; tanpa CI; tanpa versi index |

#### Temuan yang mengejutkan (semua terbukti eksekusi)

1. **Verifier buta angka**: `"4 bulan upah"` dan `"40 bulan upah"` menghasilkan peringatan **identik** (0). Akar: `len(token) > 2` membuang angka 1–2 digit.
2. **Asimetri terbalik**: `"Pasal 40 ayat (2)"` yang SAH ditolak; `"UU Nomor 999 Tahun 2099"` yang FIKTIF lolos.
3. **Halusinasi yang sudah terdeteksi tetap terbit** selama ada satu kalimat lain yang bersandar.
4. **Satu akhiran `-nya`** membalik jawaban: `"Berapa pesangonnya?"` → "dasar hukum tidak ditemukan".
5. **Ambang 0,40 tanpa titik pisah bersih**: `"siapa presiden indonesia"` = 0,50 = `"apa dasar hukum cuti haid"`. Rumusnya juga kehilangan satu faktor secara aljabar (0 selisih dari 198 kombinasi).

#### Koreksi atas audit sebelumnya

Dua klaim di draf audit saya sendiri **terbukti salah** dan dikoreksi: `k` di fixture ternyata seragam 3 (bukan "konflik konfigurasi"), dan `uu13-2003-pasal-81` adalah cuti **haid**, bukan cuti tahunan. Reviewer Argon yang menemukan keduanya; saya verifikasi ulang sebelum menerima.

#### Lima commit perbaikan

| Commit | Isi | Metrik |
|---|---|---|
| `519a31f` | Audit + rencana | — |
| `01f136d` | Split dev/holdout, 17 regression guard | gate independen dari tuning |
| `d5cd10f` | A1–A4 (hukum) + B1–B8 (retrieval) | dev Recall 0.596 → 0.880 |
| `8d72e06` | C4–C8 (operasi) | DB parsial 2/30 → 3/33 |
| `94c70e3` | A-1 regresi UI + B-8/B-9/B-10/UI-1 | UI konsisten dgn backend |
| `247042a` | LI.1–LI.4 (bug hanya pada provider nyata) | 5/5 pertanyaan benar |
| `2dbd1f1` | UI-2 indikator progres | 5 tahap, 0–22 s |

#### Yang paling penting dicatat

**Uji provider nyata menemukan sistem GAGAL pada pertanyaan pesangon** meski 13 skrip tes dan gate PASS. Tiga bug penyebabnya semuanya tidak mungkin terlihat dengan `mock_llm`:

1. Teks hukum menulis `"0,5 (nol koma lima) kali"` — pola regex gagal pada bentuk itu, sehingga jawaban yang **mengutip persis** pasal dituduh mengarang angka.
2. `"masa kerja 2 tahun"` adalah **fakta pengguna**, bukan kutipan pasal — tetapi dituntut ada di bukti.
3. Judul dan saran praktis dinilai klaim hukum, membuang 7–8 kalimat dari jawaban yang baik.

Pelajaran yang sudah tercatat sekali di §14 dan terulang: **metrik hijau hanya membuktikan kontrak lokal konsisten.** Kali ini di lapisan verifikasi klaim, bukan lapisan provider.

#### Batas yang TETAP ADA (jangan diklaim tertutup)

Dikunci sebagai asersi **non-blocking** yang mencetak "BATAS DIKETAHUI":

- `"masa kerja 3 tahun → 8 bulan upah"` **lolos** (angka 8 & satuan "bulan" ada di tabel pasal 40) — butuh NLI, F2
- Negasi terbalik `"tidak wajib"` vs `"wajib"` **lolos** — F2
- Kueri awam dengan kata asing (`shift`, `aturan`) **ditolak** — butuh embedding, F1
- Klaim terhadap bukti tercemar bernilai `support=1.0` — mitigasi sebenarnya adalah kontrol akses tulis korpus (D-1), bukan prompt
