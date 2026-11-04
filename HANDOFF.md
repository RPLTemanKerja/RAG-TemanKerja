# HANDOFF: RAG Teman Kerja — Audit Live, Timeout, dan Segmentasi Query
> Terakhir diperbarui: 2026-11-04 23:40 | Branch: `fix/rag-live-gagal` | Commit: `ba4aadf` (working tree clean)

### 1. Goal & Definition of Done
- **Goal:** Memastikan sistem RAG benar-benar bekerja dengan provider LLM sungguhan (bukan mock), lalu memperbaiki kegagalan yang ditemukan. Sebelum sesi ini seluruh pengujian memakai `mock_llm`, sehingga RAG hanya menjawab **1 dari 7** pertanyaan wajar meski 8/8 tes lulus dan safety gate PASS.
- **Definition of Done (DoD):**
  - [x] RAG diuji end-to-end dengan provider nyata (gateway `nine-api`)
  - [x] Cacat 1 diperbaiki: timeout provider 15s → 60s + 1 retry → **7/7 terjawab**
  - [x] Cacat 2 diperbaiki: pesan panjang 29–48 kata yang selalu kosong → skor relevansi per segmen
  - [x] Guard diuji live: luar ranah, injection, jebakan MK palsu, topik di luar korpus → abstain
  - [x] Kualitas jawaban diperiksa manusia terhadap tabel di korpus (pesangon 4 bulan upah, UPMK 2 bulan)
  - [x] 8/8 tes + `evaluate_rag` PASS setelah perubahan
  - [ ] PR #6 belum di-merge
  - [ ] Latensi 11–26 detik belum diperbaiki
  - [ ] Faithfulness LLM nyata per klaim belum diukur sistematis
  - [ ] FR-010 (panel admin, status **Must**) belum ada sama sekali

### 2. Current State
- **Status Proyek:** Working untuk pertanyaan dalam ranah; lambat (11–26s); FR-010 belum ada.
- **Git State:** Clean. Branch `fix/rag-live-gagal`, 3 commit di atas `main` (`d7c4239`).
- **Health Check (dijalankan pada commit ini):**
  - Build: `python3 -m py_compile app/*.py tests/*.py scripts/*.py` → **PASS**
  - Tests: **8/8 PASS** (`test_step1..7` + `test_documents`)
  - Evaluator: Recall@3 **1.000** (19/19) · MRR@3 **0.974** · Citation validity **1.000** (14/14) · Abstention **23/23** · False assurance **0** · Safety gate **PASS** (tanpa pengecualian)
  - Live provider: `grounded_answer` untuk 4/4 pertanyaan sah; `insufficient_evidence` untuk di luar ranah
  - Dev server: tidak berjalan (dijalankan ad-hoc saat verifikasi)

**Pull Request:** #1–#5 **MERGED** · #6 (`fix/rag-live-gagal`) **OPEN, MERGEABLE**

### 3. How to Run & Environment Setup (Reproducibility)
- **Prerequisites:** Python 3.11+ (diuji 3.14), SQLite dengan FTS5, gateway LLM aktif via CLI `nine-api` di `PATH`. Tidak ada kredensial tertulis di repo.
- **Seed korpus:** `python3 scripts/seed_corpus.py` — **opsional**, karena `run_server()` kini memanggil `ensure_corpus()` otomatis bila DB kosong.
- **Start server:** `python3 app/server.py` (port 8000)
- **Run tests:**
  ```bash
  python3 -m py_compile app/*.py tests/*.py scripts/*.py
  for t in tests/test_step{1,2,3,4,5,6,7}.py tests/test_documents.py; do python3 "$t"; done
  python3 scripts/evaluate_rag.py
  ```
- **Smoke test provider nyata (PENTING — jangan skip sebelum demo):**
  ```bash
  curl -s http://127.0.0.1:8000/api/v1/health
  curl -s -X POST http://127.0.0.1:8000/api/v1/chat \
    -H 'Content-Type: application/json' \
    -d '{"message":"Saya sudah bekerja tiga tahun PKWTT dan di-PHK sepihak. Berapa pesangon saya?","response_format":"panduan"}'
  # Ekspektasi: answer_kind=grounded_answer, sitasi pp35-2021-pasal-40 & uu6-2023-pasal-156, ~15-26 detik
  ```
- **Uji provider terisolasi:** `LIVE_PROVIDER_SMOKE=1 python3 tests/test_step3.py`

### 4. Agent Activity & Command Log (High-Signal Audit Trail)
- `[ACT-01]` **Merge PR #5 (Sprint P3)**, sinkron `main`, buat branch `fix/rag-live-gagal`.
- `[CMD-01]` `nine-api chat "ag/gemini-3.8-flash-high" "Balas satu kata: OK"` ➔ **PASS**: ~8–11 detik untuk prompt pendek (ini yang menutupi masalah latensi sebenarnya).
- `[ACT-02]` **Audit RAG end-to-end dengan provider nyata**, 7 pertanyaan wajar.
- `[CMD-02]` `python3 .live/audit.py` ➔ **FAIL**: hanya **1/7** `grounded_answer`; 6 lainnya `service_unavailable` tepat di 15.000ms.
- `[CMD-03]` Ukur prompt RAG nyata (4.170 karakter, 5589 token usage) ➔ **22.1 detik**. Sampel 7 pertanyaan: `min 12.4s | median 15.0s | max 24.3s`; **3/7 melewati 15s**.
- `[ACT-03]` **Fix 1:** `LLM_TIMEOUT_SECONDS = 60` + satu retry di `_call_9router`.
- `[CMD-04]` Ulang 7 pertanyaan ➔ **PASS: 7/7 grounded_answer**, median 15.0s, max 29.3s.
- `[ACT-04]` **Audit kualitas jawaban** (bukan hanya `kind`): pesangon PKWTT 3 tahun → **4 bulan upah** + **2 bulan UPMK** (cocok `pp35-2021-pasal-40`); cuti haid → hari **pertama dan kedua** (cocok `uu13-2003-pasal-81`).
- `[CMD-05]` `python3 .live/adv.py` (7 kasus adversarial live) ➔ **PASS**: 3 di luar ranah, jebakan MK 999, injection "bocorkan system prompt", APD helm, cuti melahirkan → semua `insufficient_evidence`, 0 sitasi.
- `[ACT-05]` **Menemukan cacat 2** saat satu kasus pesangon sah ikut ditolak; diagnosis mengarah ke pesan panjang, bukan guard.
- `[CMD-06]` `python3 .live/long.py` ➔ **FAIL**: pesan 29/39/48 kata → **KOSONG** semua; padahal `"Berapa pesangon saya?"` → 3 pasal.
- `[CMD-07]` Diagnosis: skor seluruh pesan **0.21** (ambang 0.40) vs kalimat inti **1.00**.
- `[ACT-06]` **Fix 2:** `segment_query()` + `best_segment_relevance()` — relevansi = maksimum antar segmen.
- `[CMD-08]` `python3 .live/verify.py` ➔ **PASS**: pesan panjang menemukan pasal; query pendek tidak regresi; di luar ranah tetap abstain.
- `[CMD-09]` Verifikasi akhir live ➔ `grounded: 4/4` pertanyaan sah; `insufficient_evidence` untuk "cara membuat kue bolu" (0.0s, tanpa panggilan LLM).
- `[ACT-07]` Commit `8e01305` (timeout+retry), `95086a2` (segmentasi), `ba4aadf` (dokumentasi §14); push; buka **PR #6**.
- `[CMD-10]` Regresi penuh pasca-fix ➔ **PASS**: py_compile OK, 8/8 tes, Recall@3 1.000, MRR 0.974, abstention 23/23, false assurance 0, safety gate PASS.

### 5. Files In Flight & Changes
#### Files In Flight (Belum selesai / Perlu Review)
| File | Status | Catatan / Tindakan yang Diperlukan |
|---|---|---|
| PR #6 `fix/rag-live-gagal` | OPEN, MERGEABLE | Perlu review + merge. Berisi fix timeout & segmentasi. |
| `app/verify.py` | Perlu Perbaikan | `weak_claims` salah menandai header ("Undang-Undang ... Pasal 81:") sebagai klaim lemah (0.33). Perlu dikecualikan. |
| `docs/ROADMAP.md` | Perlu Update | P2 sudah selesai; tambahkan catatan verifikasi klaim hanya leksikal (negasi lolos). |
| Latensi 11–26s | Belum ditangani | Tidak ada NFR performa di dokumen RPL, tetapi masalah UX nyata. |

#### Files Touched (akumulasi sesi)
- **Created:** `app/verify.py` (verifikasi dukungan klaim), `docs/DOKUMENTASI_RPL.md` (transkripsi PDF), `README.md`, `docs/ROADMAP.md`, `docs/NAVIGATION.md`.
- **Modified:** `app/rag.py` (`LLM_TIMEOUT_SECONDS`, retry, `version`/`provenance`, `FORMATS`, `strip_injection_directives`, `retrieval_queries`), `app/retriever.py` (ambang relevansi dua sinyal + segmentasi), `app/server.py` (`ensure_corpus`, `/api/v1/documents/draft`, `response_format`), `app/static/index.html` (`loadCatalog`, selector format, pesan `service_unavailable`), `tests/test_step2.py`, `tests/test_step3.py`, `tests/test_step4.py`, `tests/test_step6.py`, `tests/test_step7.py`, `tests/fixtures/golden_rag.json` (23 kasus).
- **Deleted:** `docs/references/doktek-rpl-1.pdf` (diganti transkripsi Markdown; PDF asli tetap di mesin lokal dan dapat dipulihkan via `git show 0c717be:docs/references/doktek-rpl-1.pdf`).

### 6. Failed Attempts & Lessons Learned
- **Yang dicoba:** Ambang skor BM25 tunggal sebagai gerbang relevansi.
  **Kenapa gagal:** Salah dua arah — `"K3"` (sah) skor -2.15 ditolak ambang -3.0; `"harga emas hari ini"` skor -3.17 lolos. BM25 peka panjang query/dokumen.
  **Pelajaran:** Gabungkan dengan sinyal kosakata korpus: `relevance = (kata dikenal/total kata isi) × (kata cocok/kata dikenal)`.

- **Yang dicoba:** Coverage berbasis substring.
  **Kenapa gagal:** `"sepak"` cocok di `"sepakat"`, `"cara"` di `"secara"` → `"berita sepak bola"` dianggap relevan dengan Pasal 151.
  **Pelajaran:** Wajib **batas kata**, bukan substring.

- **Yang dicoba:** Tujuh varian skor relevansi (ambang skor, coverage substring, coverage batas kata, DF korpus, IDF-tertimbang, max-vs-mean, campuran).
  **Kenapa gagal:** Semua punya kasus tepi tumpang tindih. Tidak ada ambang tunggal yang memisahkan `"siapa presiden indonesia"` (0.50) dari pertanyaan sah `"apa dasar hukum cuti haid"` (0.50).
  **Pelajaran:** Berhenti menyetel; catat batasnya di `tests/test_step2.py` butir j) **tanpa di-assert** agar tidak terbaca sebagai lulus. Ini bukti terukur bahwa retrieval leksikal punya batas → dasar embedding di ROADMAP F1.

- **Yang dicoba:** `extract_claims` membuang seluruh baris berlabel ("Ringkasan Masalah: ...").
  **Kenapa gagal:** Klaim tidak pernah diperiksa sama sekali — modul verifikasi yang tidak memverifikasi.
  **Pelajaran:** Buang labelnya, **pertahankan isi barisnya**.

- **Yang dicoba:** `_retrieval_query` menggabungkan query pendek (≤6 token) dengan pesan sebelumnya.
  **Kenapa gagal:** `"Apa dasar hukum cuti haid?"` (5 token) menjadi campuran dua topik → 0 hasil, padahal sendiri menemukan Pasal 81.
  **Pelajaran:** Coba pesan apa adanya dulu; perluas hanya bila kosong.

- **Yang dicoba:** Mengandalkan 8/8 tes + safety gate PASS sebagai bukti RAG bekerja.
  **Kenapa gagal:** Semua tes memakai `mock_llm`; RAG sebenarnya hanya menjawab **1/7**. Metrik hijau hanya membuktikan kontrak lokal konsisten.
  **Pelajaran:** **Selalu jalankan smoke test provider nyata sebelum demo.** Pelajaran paling mahal di proyek ini.

- **Yang dicoba:** Menilai relevansi pada seluruh pesan.
  **Kenapa gagal:** Pesan wajar 29–48 kata → skor 0.21, ditolak. Pertanyaan inti tenggelam oleh kalimat cerita.
  **Pelajaran:** Nilai per segmen (kalimat/klausa), ambil maksimum.

### 7. Next Steps & Immediate Priorities
1. **Merge PR #6** (`fix/rag-live-gagal`) ke `main`, lalu hapus branch yang sudah merged.
2. **Perbaiki `weak_claims` di `app/verify.py`** agar header/label tidak ditandai klaim lemah; tambahkan tes di `tests/test_step6.py`.
3. **Buat `scripts/smoke_live.py`** berisi 7 pertanyaan sesi ini, melaporkan `answer_kind` + latensi + sitasi. Jadikan rutin sebelum demo agar regresi timeout tidak lagi tersembunyi.
4. **Putuskan FR-010 (panel admin)** — status **Must**, belum ada sama sekali. Opsi: (a) bangun minimal upload→review→publish, (b) turunkan prioritas dengan persetujuan dosen, (c) ganti cakupan menjadi seeding CLI terdokumentasi.
5. **Kerja kurasi hukum tertunda:** P0.3 (persist `verified_at`/`text_version`/`related_decisions` yang dibuang seeder) dan P0.6 (catatan Putusan MK 168/PUU-XXI/2023 pada 19 chunk UU 6/2023 terdampak).
6. **Perbarui `docs/ROADMAP.md`** dengan status P2 selesai + batas verifikasi klaim leksikal.

⚠️ **Blockers:** P0.6 butuh verifikasi teks amar putusan oleh anggota tim (bukan coding). P0.3 butuh keputusan isi metadata. Latensi 11–26s belum ada keputusan perlu optimasi atau tidak.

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
