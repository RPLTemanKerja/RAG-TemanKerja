# Teman Kerja

[![CI](https://github.com/RPLTemanKerja/RAG-TemanKerja/actions/workflows/ci.yml/badge.svg)](https://github.com/RPLTemanKerja/RAG-TemanKerja/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Dependencies](https://img.shields.io/badge/Dependencies-stdlib--only-brightgreen)
![SQLite](https://img.shields.io/badge/Search-SQLite%20FTS5%20%2B%20RRF-lightgrey)
![License](https://img.shields.io/badge/License-MIT-yellow)

Aplikasi web **Chatbot RAG Ketenagakerjaan Indonesia** yang membantu pekerja memahami hak ketenagakerjaan melalui rujukan pasal hukum yang dapat diverifikasi, klarifikasi kasus terstruktur, draf aduan bipartit, dan ringkasan rujukan LBH.

> **Disclaimer:** Proyek ini adalah **prototipe akademik** (RPL-Kelompok 2-2026, Program Studi Teknik Informatika, Universitas Padjadjaran). Sistem ini **bukan** pengacara digital, bukan nasihat hukum final, dan bukan kanal pelaporan resmi otomatis ke instansi pemerintah.

---

## Daftar Isi

- [Latar Belakang dan Solusi](#latar-belakang-dan-solusi)
- [Fitur Utama](#fitur-utama)
- [Tech Stack](#tech-stack)
- [Arsitektur](#arsitektur)
- [Memulai](#memulai)
- [Konfigurasi](#konfigurasi)
- [Penggunaan dan Referensi API](#penggunaan-dan-referensi-api)
- [Struktur Proyek](#struktur-proyek)
- [Korpus Hukum](#korpus-hukum)
- [Pengujian dan Evaluasi](#pengujian-dan-evaluasi)
- [Batasan dan Peringatan](#batasan-dan-peringatan)
- [Roadmap](#roadmap)
- [Dokumentasi Terkait](#dokumentasi-terkait)
- [Kontribusi dan Lisensi](#kontribusi-dan-lisensi)

---

## Latar Belakang dan Solusi

Sebagian besar pekerja di Indonesia belum tergabung dalam serikat pekerja, sehingga saat menghadapi perselisihan (PHK sepihak, upah tidak dibayar, kompensasi PKWT, atau pelanggaran jam kerja) mereka kesulitan menelusuri pasal hukum yang tepat dan menyusun argumen tertulis. Pencarian mandiri di internet sering menghasilkan informasi yang tidak terstruktur, usang, atau sulit diverifikasi.

**Teman Kerja** menjembatani kesenjangan tersebut dengan arsitektur *Retrieval-Augmented Generation* (RAG) yang mengutamakan **kejujuran bukti**: setiap rujukan pasal direkonsiliasi langsung ke database korpus resmi oleh backend, klaim angka dan negasi diperiksa sebelum jawaban terbit, dan sistem memilih *abstain* ketika bukti tidak mencukupi.

---

## Fitur Utama

- **Konsultasi RAG Berbasis Bukti (`POST /api/v1/chat`):** Menjawab pertanyaan keluhan dengan format terstruktur (`panduan` langkah atau `ringkasan` pasal) serta pelacakan `complaint_state` (`PKWT`/`PKWTT`, masa kerja, topik) lintas giliran.
- **Hybrid Retrieval + RRF (`app/retriever.py`, `app/embeddings.py`):** Menggabungkan SQLite FTS5 BM25, indeks TF-IDF unigram/bigram/character n-gram lokal, leksikon istilah awam berbasis JSON ([`data/lexicon_id.json`](data/lexicon_id.json)), koreksi ejaan konservatif, serta *Reciprocal Rank Fusion* (RRF), plus adapter embedding eksternal opsional (`TEMAN_KERJA_EMBED_URL`).
- **Verifikasi Multi-Lapis & Anti-Halusinasi (`app/rag.py`, `app/verify.py`):**
  - Rekonsiliasi ID sitasi langsung ke database (judul, pasal, ayat, URL sumber tidak pernah diambil dari teks bebas model).
  - Pemeriksaan nomor pasal/ayat, identitas peraturan, dan pasangan angka nominal.
  - Guard pembalikan negasi (`unsupported_polarity_claims`) dan pemetaan baris tabel masa kerja (`unsupported_table_mappings`).
  - Delimitasi konteks `<korpus>…</korpus>` terhadap prompt injection dan jalur *abstain* konservatif (`insufficient_evidence` / `ungrounded_generation`).
- **Metadata Kurasi & Catatan Putusan MK 168/PUU-XXI/2023:** Kolom `verified_at`, `text_version`, `related_decisions`, `verification_note`, dan `content_hash` dipersist di SQLite dan ditampilkan pada respons API maupun kartu sitasi UI.
- **Multi-Layer Caching Sadar Versi Korpus (`app/cache.py`):** `CorpusCache`, `RetrievalCache`, `EmbeddingCache`, dan `VerifiedFAQResponseCache` (opt-in, stateless, bebas PII) dengan invalidasi otomatis melalui trigger tabel `corpus_meta`.
- **Katalog & Pencarian Regulasi Mandiri (`GET /api/v1/laws`, `GET /api/v1/laws/search`):** Penelusuran korpus peraturan secara *read-only* untuk publik.
- **Draf Perundingan Bipartit & Ringkasan LBH (`POST /api/v1/documents/draft`):** Penyusunan draf teks dengan persetujuan (*consent*) eksplisit per artefak dan rekonsiliasi sitasi ke database.
- **Hardening Operasional:** Adapter LLM HTTP OpenAI-kompatibel (`app/llm.py`) dengan pemisahan pesan `system`/`user` (mendukung *provider prompt caching* & batas peran OWASP LLM01), per-IP *sliding-window rate limiter* (`429`), batas konkurensi LLM (`503`), CORS terkonfigurasi, dan structured JSON logging tanpa isi keluhan.

---

## Tech Stack

| Komponen | Teknologi | Keterangan |
|---|---|---|
| Bahasa & Runtime | Python 3.11+ | *Stdlib-only* (tanpa dependensi `pip` eksternal) |
| Database & Search | SQLite 3.35+ (FTS5) + TF-IDF lokal | Full-text BM25 + *character/word n-gram* + RRF |
| HTTP Server | `http.server.ThreadingHTTPServer` | REST API JSON + static frontend |
| Frontend | HTML5, CSS3, Vanilla JS | Satu berkas statis ([`app/static/index.html`](app/static/index.html)), tanpa bundler |
| LLM Provider | Endpoint HTTP OpenAI-kompatibel / CLI lokal | Dikonfigurasi via `.env`; tanpa provider pun server tetap berjalan dengan fallback jujur |
| CI | GitHub Actions | Uji `py_compile`, 15 skrip tes, dan gate holdout |

---

## Arsitektur

```text
Browser (app/static/index.html)
        │  fetch JSON + X-Session-Token
        ▼
app/server.py ── ThreadingHTTPServer · RateLimiter · CORS · JSON Access Log
        │
        ├── app/db.py          SQLite + FTS5 + trigger corpus_meta + sesi
        ├── app/cache.py       CorpusCache · RetrievalCache · EmbeddingCache · FAQ Cache
        ├── app/retriever.py   Leksikon · Koreksi ejaan · BM25 + RRF · Filter status
        ├── app/embeddings.py  CharWordTfidfIndex lokal + adapter embedding eksternal
        ├── app/rag.py         Orkestrasi RAG · complaint_state · <korpus> · rekonsiliasi
        ├── app/verify.py      Cek klaim, pasal/UU, angka nominal, negasi, baris tabel
        ├── app/llm.py         Adapter HTTP OpenAI-kompatibel + fallback CLI
        └── app/documents.py   Generator draf bipartit & ringkasan LBH (consent-gated)
```

Diagram alur lengkap (12 diagram Mermaid) tersedia di [`docs/ARSITEKTUR_RAG_DIAGRAM.md`](docs/ARSITEKTUR_RAG_DIAGRAM.md).

---

## Memulai

### Prasyarat

- **Python 3.11+** (diuji pada Python 3.12 di CI dan 3.14 secara lokal)
- **SQLite 3.35+** dengan ekstensi **FTS5** (bawaan Python modern)
- *(Opsional)* Endpoint LLM kompatibel OpenAI (`TEMAN_KERJA_LLM_BASE_URL`) atau gateway CLI lokal `nine-api` di `PATH` untuk mengaktifkan generasi jawaban nyata

### Instalasi dan Menjalankan

```bash
git clone https://github.com/RPLTemanKerja/RAG-TemanKerja.git
cd RAG-TemanKerja
cp .env.example .env
python3 scripts/seed_corpus.py
python3 app/server.py
```

Server berjalan di `http://127.0.0.1:8000`. Database lokal (`data/teman_kerja.db`) tidak dilacak Git dan akan di-seed otomatis oleh `app/server.py` jika masih kosong atau parsial.

---

## Konfigurasi

Salin [`.env.example`](.env.example) menjadi `.env` dan sesuaikan nilainya (jangan pernah meng-commit `.env` ke Git):

| Variabel | Contoh / Default | Fungsi |
|---|---|---|
| `TEMAN_KERJA_MODEL` | `ag/gemini-3.8-flash-high` | Nama model LLM yang digunakan |
| `TEMAN_KERJA_LLM_BASE_URL` | `https://api.example.invalid/v1` | URL base endpoint OpenAI-kompatibel (jika kosong, fallback ke CLI `nine-api`) |
| `TEMAN_KERJA_LLM_API_KEY` | `replace-with-your-api-key` | API key untuk endpoint LLM HTTP |
| `TEMAN_KERJA_LLM_TIMEOUT` | `60` | Batas waktu panggilan LLM (detik) |
| `TEMAN_KERJA_EMBED_URL` | `http://127.0.0.1:11434/v1` | Opsional: endpoint embedding eksternal (mis. BGE-M3) |
| `TEMAN_KERJA_EMBED_MODEL` | `bge-m3` | Nama model embedding eksternal |
| `TEMAN_KERJA_EMBED_API_KEY` | `replace-with-your-embed-key` | API key untuk endpoint embedding eksternal |
| `TEMAN_KERJA_ENABLE_RESPONSE_CACHE` | `0` | Set `1` untuk mengaktifkan cache jawaban FAQ stateless bebas PII |
| `TEMAN_KERJA_CORS_ORIGIN` | `*` | Origin CORS yang diizinkan |
| `TEMAN_KERJA_RATE_LIMIT_RPM` | `60` | Batas permintaan `POST` per IP per menit (`0` untuk menonaktifkan) |
| `TEMAN_KERJA_DEBUG` | `0` | Set `1` untuk level log `DEBUG` |

---

## Penggunaan dan Referensi API

| Method & Path | Fungsi | Autentikasi |
|---|---|---|
| `GET /api/v1/health` | Status kesehatan server (`{"status": "ok", "app": "teman-kerja"}`) | Publik |
| `GET /api/v1/laws` | Daftar seluruh dokumen regulasi di korpus | Publik |
| `GET /api/v1/laws/search?q=...` | Pencarian pasal dan topik regulasi | Publik |
| `POST /api/v1/chat` | Konsultasi RAG (`message`, opsional `session_id`, `response_format`) | Token sesi (`X-Session-Token` untuk sesi lanjutan) |
| `GET /api/v1/sessions/{id}` | Riwayat percakapan satu sesi | Wajib header `X-Session-Token` |
| `POST /api/v1/documents/draft` | Menyusun draf bipartit (`kind=bipartit`) atau ringkasan LBH (`kind=lbh`) | Wajib `consent: true` |

### Contoh Permintaan

```bash
# Cek kesehatan server
curl -s http://127.0.0.1:8000/api/v1/health

# Cari pasal terkait pesangon
curl -s "http://127.0.0.1:8000/api/v1/laws/search?q=pesangon"

# Kirim pertanyaan konsultasi
curl -s -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Berapa pesangon saya jika bekerja 3 tahun PKWTT dan di-PHK?","response_format":"panduan"}'
```

---

## Struktur Proyek

```text
.
├── .env.example                 # Template variabel lingkungan (tanpa rahasia)
├── .github/workflows/ci.yml     # Pipeline CI (py_compile, 15 tes, gate holdout)
├── AGENTS.md                    # Aturan kerja AI coding agent
├── HANDOFF.md                   # Log audit, status terkini, dan utang teknis
├── README.md
├── app/
│   ├── cache.py                 # Multi-layer cache sadar versi korpus
│   ├── db.py                    # Skema SQLite, FTS5, trigger corpus_meta, sesi
│   ├── documents.py             # Generator draf bipartit & ringkasan LBH
│   ├── embeddings.py            # TF-IDF lokal, adapter embedding eksternal, RRF
│   ├── llm.py                   # Adapter HTTP LLM + fallback CLI
│   ├── rag.py                   # Orkestrasi RAG, complaint_state, rekonsiliasi
│   ├── retriever.py             # Pencarian hybrid BM25 + RRF & filter status
│   ├── server.py                # HTTP API stdlib, rate limiter, CORS, logging
│   ├── static/index.html        # Antarmuka web konsultasi & katalog
│   └── verify.py                # Verifikasi klaim, angka, pasal, negasi, tabel
├── data/
│   ├── lexicon_id.json          # Leksikon istilah awam -> istilah korpus
│   └── seeds/                   # Korpus hukum terkurasi (3 dokumen / 33 chunk)
├── docs/                        # Dokumentasi RPL, arsitektur, audit, roadmap
├── scripts/
│   ├── evaluate_live_rag.py     # Evaluasi opt-in terhadap provider LLM nyata
│   ├── evaluate_rag.py          # Evaluator kontrak & retrieval (dev/holdout)
│   └── seed_corpus.py           # Seeder idempoten korpus ke SQLite
└── tests/
    ├── fixtures/                # Golden dataset (32 dev + 8 holdout beku)
    ├── test_documents.py        # Uji domain draf bipartit & ringkasan LBH
    └── test_step1.py..14.py     # Suite verifikasi deterministik (15 skrip)
```

---

## Korpus Hukum

| Dokumen | Cakupan | Sumber Resmi |
|---|---|---|
| **PP No. 35 Tahun 2021** | 11 pasal — PKWT, kompensasi, PHK, pesangon/UPMK/UPH, SP, resign (termasuk catatan keterkaitan MK 168/PUU-XXI/2023 pada 4 pasal) | [JDIH BPK](https://peraturan.bpk.go.id/Details/161241/pp-no-35-tahun-2021) |
| **UU No. 6 Tahun 2023** | 19 pasal — klaster ketenagakerjaan (termasuk catatan **Putusan MK No. 168/PUU-XXI/2023** pada 8 pasal terdampak) | [JDIH BPK](https://peraturan.bpk.go.id/Details/246523/uu-no-6-tahun-2023) |
| **UU No. 13 Tahun 2003** | 3 pasal terkurasi — cuti haid (Pasal 81), K3 (Pasal 86), serikat pekerja (Pasal 104) | [JDIH Kemnaker](https://jdih.kemnaker.go.id/) |

Korpus dikurasi manual dan **bukan** teks konsolidasi resmi. Status keberlakuan pasal harus selalu diperiksa kembali pada sumber resmi.

---

## Pengujian dan Evaluasi

```bash
# 1. Kompilasi seluruh modul Python
python3 -m py_compile app/*.py tests/*.py scripts/*.py

# 2. Jalankan seluruh suite tes deterministik (tanpa panggilan provider berbayar)
for t in tests/test_step{1..14}.py tests/test_documents.py; do python3 "$t"; done

# 3. Jalankan gate evaluasi holdout (beku dengan sha256)
python3 scripts/evaluate_rag.py

# 4. Laporan tambahan pada dev set (untuk tuning, bukan gate)
python3 scripts/evaluate_rag.py --dev

# 5. (Opsional) Evaluasi dengan provider LLM nyata
LIVE=1 python3 scripts/evaluate_live_rag.py --n 5
```

### Hasil Terukur (Korpus 3 Dokumen / 33 Chunk)

| Evaluasi | Hasil Aktual | Metode |
|---|---|---|
| Suite Deterministik (`test_step1..14` + `test_documents`) | **15/15 PASS** | Database sementara + *mock* LLM/HTTP lokal |
| Holdout Gate (`golden_holdout.json`, `n=8`) | Recall@3 **1.000 (6/6)** · Abstention **8/8** · False assurance **0** · Retrieval bocor **0** | Evaluasi lokal deterministik (kontrak & retrieval) |
| Dev Set (`golden_dev.json`, `n=32`) | Recall@3 **0.940 (23.5/25)** · MRR@3 **0.840** · Abstention **32/32** · False refusal **0** | Evaluasi lokal deterministik (kontrak & retrieval) |

> Angka di atas mengukur retrieval dan kontrak guardrails lokal secara deterministik, **bukan** faithfulness jawaban LLM nyata.

---

## Batasan dan Peringatan

- **Cakupan korpus sempit:** Baru memuat 33 pasal dari 3 peraturan; belum mencakup PP Pengupahan (PP 36/2021 jo. PP 51/2023), Permenaker THR, UU PPHI (UU 2/2004), atau UU KIA (UU 4/2024).
- **Retrieval lokal masih leksikal + TF-IDF:** Tanpa provider embedding neural eksternal (`TEMAN_KERJA_EMBED_URL`), sinonim awam di luar [`data/lexicon_id.json`](data/lexicon_id.json) dapat gagal ditemukan.
- **Verifikasi klaim bersifat heuristik/leksikal:** Guard negasi dan baris tabel sudah menutup kasus umum, namun belum setara model NLI penuh.
- **Belum ada autentikasi SSO, panel admin web, redaksi PII otomatis, maupun ekspor `.docx`.**

---

## Roadmap

- [x] Fondasi RAG leksikal + rekonsiliasi sitasi DB + abstain konservatif
- [x] Persistensi metadata kurasi & catatan Putusan MK 168/PUU-XXI/2023
- [x] Multi-layer caching sadar versi korpus & trigger SQLite
- [x] Hybrid retrieval (BM25 + TF-IDF n-gram + RRF) & leksikon data-driven
- [x] Adapter LLM HTTP OpenAI-kompatibel, `complaint_state`, guard negasi/tabel, dan rate limiter
- [ ] Migrasi ke PostgreSQL + `pgvector` dengan embedding multilingual (mis. BGE-M3)
- [ ] Verifikasi dukungan klaim berbasis NLI / *LLM-as-judge*
- [ ] Panel admin web untuk kurasi korpus (FR-010)
- [ ] Autentikasi OAuth 2.0 / SSO (NFR-001), redaksi PII & TTL sesi
- [ ] Ekspor draf aduan ke format `.docx` / PDF (NFR-003)

---

## Dokumentasi Terkait

| Dokumen | Isi |
|---|---|
| [`docs/REQUIREMENTS_AND_DECISIONS.md`](docs/REQUIREMENTS_AND_DECISIONS.md) | Pemetaan FR/NFR dan keputusan terbuka |
| [`docs/RAG_ARCHITECTURE.md`](docs/RAG_ARCHITECTURE.md) | Desain arsitektur target (PostgreSQL/pgvector) |
| [`docs/ARSITEKTUR_RAG_DIAGRAM.md`](docs/ARSITEKTUR_RAG_DIAGRAM.md) | 12 diagram Mermaid arsitektur aktual |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Tahapan MVP dan progres aktual |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Rencana perbaikan prototype dan product final |
| [`docs/DOKUMENTASI_RPL.md`](docs/DOKUMENTASI_RPL.md) | Transkripsi baseline dokumen RPL 2.0 |
| [`HANDOFF.md`](HANDOFF.md) | Status teknis terkini, log audit, dan utang teknis |

---

## Kontribusi dan Lisensi

### Kontribusi

1. Buat branch fitur atau perbaikan dari `main` (`feat/...` atau `fix/...`).
2. Gunakan format pesan commit *Conventional Commits* (`feat(scope): ...`, `fix(scope): ...`).
3. Pastikan seluruh tes (`test_step1..14` + `test_documents`) dan `python3 scripts/evaluate_rag.py` lulus sebelum membuka Pull Request.
4. Jangan pernah meng-commit `.env`, database lokal (`*.db`), atau data keluhan pengguna nyata.

### Lisensi

Proyek ini dilisensikan di bawah **MIT License** — lihat berkas [`LICENSE`](LICENSE) untuk detailnya.
