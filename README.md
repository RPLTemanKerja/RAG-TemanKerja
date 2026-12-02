# Teman Kerja — Chatbot RAG Ketenagakerjaan Indonesia

Aplikasi web berbasis *Retrieval-Augmented Generation* (RAG) yang membantu pekerja
Indonesia memahami permasalahan ketenagakerjaan melalui dokumen hukum yang dapat
diverifikasi.

> **Status: prototipe akademik.** Proyek Rekayasa Perangkat Lunak, Program Studi
> Teknik Informatika, Universitas Padjadjaran (RPL-Kelompok 2-2026).
> Sistem ini **bukan** pengacara digital, bukan nasihat hukum final, dan bukan kanal
> pelaporan resmi otomatis.

---

## Apa yang sudah berjalan

| Kapabilitas | Status | Bukti |
|---|---|---|
| Chat konsultasi dengan jawaban tersitasi | Berjalan | `POST /api/v1/chat` |
| Rekonsiliasi sitasi ke database (anti-halusinasi pasal) | Berjalan | `app/rag.py` — metadata direhidrasi dari DB, bukan dari output LLM |
| Pencarian korpus hukum | Berjalan | `GET /api/v1/laws/search` |
| Katalog peraturan | Berjalan | `GET /api/v1/laws` |
| Riwayat sesi per perangkat | Berjalan | `GET /api/v1/sessions/{id}` |
| Fallback jujur saat bukti tidak cukup | Berjalan | `answer_kind = insufficient_evidence` |
| Evaluasi golden set (40 kasus: 32 dev + 8 holdout beku) | Berjalan | `scripts/evaluate_rag.py` |
| Draf aduan bipartit & ringkasan LBH | Berjalan + rekonsiliasi DB & consent | `POST /api/v1/documents/draft` |
| Panel admin, SSO, ekspor `.docx` | **Belum ada** | — |

Rencana lengkap prototype dan product final: [`docs/ROADMAP.md`](docs/ROADMAP.md).

---

## Arsitektur

Modular monolith, tanpa dependensi eksternal Python (stdlib murni).

```
Browser (app/static/index.html)
        │  fetch JSON
        ▼
app/server.py ── ThreadingHTTPServer + router manual
        │
        ├── app/db.py         SQLite + FTS5 · skema, sesi, verifikasi token
        ├── app/retriever.py  FTS5 BM25 · pencarian leksikal
        ├── app/rag.py        orkestrasi RAG · guard · prompt · rekonsiliasi sitasi
        └── app/documents.py  domain draf bipartit & ringkasan LBH
```

Alur RAG: query → retrieval BM25 → konteks ke LLM → LLM mengembalikan tag
`[CITED_CHUNKS: ...]` → **backend mencocokkan ID ke database** dan mengambil ulang
metadata resmi. ID fiktif ditolak dan jawaban jatuh ke `insufficient_evidence`.

Model bahasa dipanggil melalui gateway lokal (`nine-api`), bukan SDK provider langsung.

---

## Kebutuhan Sistem

- **Python 3.11+** (diuji pada 3.14)
- **SQLite 3.35+** dengan ekstensi **FTS5** (bawaan distribusi Python modern)
- **Gateway LLM** aktif dan CLI `nine-api` tersedia di `PATH`
  (tanpa ini, endpoint chat tetap berjalan dan mengembalikan fallback jujur)

Tidak ada `pip install`. Tidak ada `npm install`.

---

## Menjalankan

```bash
# 1. Muat korpus hukum ke SQLite (3 dokumen / 33 pasal)
python3 scripts/seed_corpus.py

# 2. Jalankan server (port 8000)
python3 app/server.py

# 3. Verifikasi
curl http://127.0.0.1:8000/api/v1/health
# {"status": "ok", "app": "teman-kerja"}
```

Buka `http://127.0.0.1:8000/` untuk antarmuka web.

> Database lokal (`data/teman_kerja.db`) **tidak** dilacak Git. Selalu jalankan
> `seed_corpus.py` setelah *clone*.

---

## Pengujian

```bash
# Kompilasi seluruh modul
python3 -m py_compile app/*.py tests/*.py scripts/*.py

# Suite deterministik (tanpa panggilan provider berbayar)
for t in tests/test_step{1..14}.py tests/test_documents.py; do python3 "$t"; done

# Evaluasi kualitas retrieval & sitasi
python3 scripts/evaluate_rag.py
```

Seluruh pengujian memakai database sementara dan *mock* LLM sehingga deterministik
dan tidak memerlukan kredensial. Uji provider sungguhan bersifat opt-in:

```bash
LIVE_PROVIDER_SMOKE=1 python3 tests/test_step3.py
```

---

## Isi Korpus

| Dokumen | Pasal | Sumber |
|---|---|---|
| PP No. 35 Tahun 2021 | 11 pasal — PKWT, alih daya, waktu kerja, PHK | [BPK](https://peraturan.bpk.go.id/Details/161241/pp-no-35-tahun-2021) |
| UU No. 6 Tahun 2023 | 19 pasal — klaster ketenagakerjaan | [BPK](https://peraturan.bpk.go.id/Details/246523/uu-no-6-tahun-2023) |
| UU No. 13 Tahun 2003 | 3 pasal — cuti haid, K3, serikat pekerja | [JDIH Kemnaker](https://jdih.kemnaker.go.id/) |

Korpus dikurasi manual dan **bukan** konsolidasi resmi. Peraturan dapat diubah
sebagian; status keberlakuan setiap pasal harus diperiksa pada sumber resmi.

---

## Pranala Dokumentasi

| Dokumen | Isi |
|---|---|
| [`docs/REQUIREMENTS_AND_DECISIONS.md`](docs/REQUIREMENTS_AND_DECISIONS.md) | Pemetaan FR/NFR, keputusan terbuka |
| [`docs/RAG_ARCHITECTURE.md`](docs/RAG_ARCHITECTURE.md) | Desain target: ingestion, retrieval, sitasi, privasi |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Tahapan MVP dan *quality gate* |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Rencana perbaikan RAG: prototype & product final |
| [`docs/NAVIGATION.md`](docs/NAVIGATION.md) | Struktur navigasi aplikasi (aktual vs rencana) |
| [`docs/DOKUMENTASI_RPL.md`](docs/DOKUMENTASI_RPL.md) | Transkripsi Markdown dokumen baseline RPL (FR/NFR/UC/UML/API) |
| [`HANDOFF.md`](HANDOFF.md) | Status teknis terkini, audit, dan utang teknis |

---

## Prinsip yang Dipegang

1. **Sitasi tidak pernah dikarang.** Identitas pasal, judul peraturan, dan URL selalu
   dibaca dari database, tidak pernah dari keluaran model.
2. **Abstain lebih baik daripada salah.** Bila bukti tidak cukup, sistem menyatakan
   keterbatasan dan menyarankan pendampingan profesional.
3. **Data pengguna bersifat sensitif.** Keluhan tidak dipakai untuk data uji; pengujian
   memakai data sintetis dan *mock*.
4. **Rencana bukan bukti implementasi.** Yang dianggap selesai hanya yang punya kode
   dan tes yang lulus.

---

## Batasan dan Peringatan

- Retrieval masih **leksikal** (BM25). Bahasa awam yang jauh dari istilah hukum dapat
  gagal menemukan pasal yang relevan.
- Verifikasi sitasi menjamin **keberadaan ID**, belum menjamin **dukungan semantik**
  terhadap klaim. Lihat utang teknis di [`HANDOFF.md`](HANDOFF.md).
- Korpus terbatas pada 33 pasal; perubahan hukum setelah tanggal kurasi belum tercermin.
- Belum ada autentikasi pengguna, retensi data, maupun redaksi PII.

**Jangan gunakan sistem ini sebagai satu-satunya dasar tindakan hukum.**

---

## Lisensi

Belum ditetapkan. Hubungi pemelihara repositori sebelum menggunakan kode di luar
konteks akademik.
