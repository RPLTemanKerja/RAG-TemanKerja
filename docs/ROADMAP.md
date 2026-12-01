# RAG ROADMAP — Prototype dan Product Final

> **Status:** Rencana kerja. Belum ada implementasi baru dari dokumen ini.
> **Tanggal:** 2026-11-04 | **Baseline kode:** `ca90bcc` | **Fokus:** RAG (FR-001, FR-002, FR-003, FR-009, FR-011)
> **Bukti diagnostik** diambil dengan menjalankan kode aktual, bukan dari dokumen.

---

## 1. Diagnosa: apa yang benar-benar rusak di RAG

Empat kegagalan terukur. Semuanya sudah direproduksi.

### D-1. Retrieval tidak punya ambang relevansi

`app/rag.py:125` → `search_law(...)` mengembalikan hasil apa pun yang cocok FTS5, lalu langsung dipakai.

```
skor terbaik DALAM ranah  : -3.321 .. -11.866
skor terbaik LUAR ranah   : -1.533 ..  -2.282
```

Ada separasi, tapi **tidak dipakai**. Akibatnya, dengan LLM yang kooperatif:

```
grounded_answer | "saya magang tidak dibayar"             -> sitasi uu6-2023-pasal-157  (salah topik)
grounded_answer | "dimarahi dan dipaksa kerja saat sakit" -> sitasi pp35-2021-pasal-15  (salah topik)
```

Sistem memberi jawaban hukum `grounded_answer` untuk pertanyaan yang retrieval-nya meleset. **Ini kebohongan hukum dengan tampilan terverifikasi.**

### D-2. Recall bahasa awam rendah dan terbukti tidak cukup diperbaiki leksikon

Uji 7 pertanyaan gaya pekerja nyata, cek apakah top-3 memuat pasal yang benar:

| Tahap | Relevan top-3 |
|---|---|
| Baseline BM25 apa adanya | **3/7 = 43%** |
| + leksikon sinonim + field weighting + ambang | **4/7 = 57%** |

Peningkatan marjinal. `"gaji saya dipotong seenaknya"` tetap 0 hasil. Ini bukti bahwa **leksikon bukan solusi**, hanya tambalan — dan alasan kuat embedding masuk ke product final.

### D-3. LLM mati dilaporkan sebagai "pasal tidak ditemukan"

`app/rag.py:52-53` mengembalikan JSON `provider_unavailable`, tetapi `generate_grounded_answer` tidak pernah mem-parsing-nya. Regex `_CITE_RE` gagal → `verified=[]` → `insufficient_evidence`.

```
llm DOWN -> insufficient_evidence | "Saya belum menemukan dasar hukum yang sesuai..."
```

Pekerja diberi tahu hukumnya tidak ada di korpus, padahal servernya cuma down. Salah satu kegagalan paling berbahaya: pengguna mengambil keputusan berdasarkan kesalahan sistem kita.

### D-4. Sitasi tervalidasi ID-nya, tidak dukungan klaimnya

`app/rag.py:133-139` merehidrasi metadata dari DB — ini **benar** dan harus dipertahankan. Tapi `rag.py:140-143` hanya memeriksa `cmap.get(i) is not None`. Narasi (`rag.py:132`) dikirim utuh tanpa disentuh, sehingga "Pasal 999 ayat (7)" di paragraf tetap lolos meski tag sitasinya valid.

---

## 2. RENCANA PROTOTYPE

**Target:** RAG yang **jujur berfungsi terbatas** — menjawab benar saat bukti ada, abstain saat tidak, dan tidak pernah mengarang. Bukan RAG yang cerdas.

**Prinsip:** *abstain yang benar lebih bernilai daripada jawaban yang salah.* Selaras dengan `AGENTS.md` aturan #6 dan UC5 dokumen RPL.

**Durasi:** 4 sprint × 1 minggu. Bisa diparalelkan 2 orang per sprint.

**Definition of Done prototype:**
1. Fresh clone → `python3 app/server.py` → 33 chunk termuat → chat jalan tanpa langkah manual.
2. 0 false assurance pada kontrol di luar ranah (terukur, bukan klaim).
3. Setiap sitasi yang terbit punya `version` + `provenance` + URL, dan nomor pasal di narasi terverifikasi.
4. Setiap FR-Must RAG punya jalur pengguna yang bisa didemokan.
5. `scripts/evaluate_rag.py` keluar `exit 0` **hanya jika** tidak ada kegagalan tersembunyi.

---

### Sprint P0 — Stabilkan fondasi (3 hari)

Tanpa ini, semua demo berisiko gagal di laptop lain.

| ID | Tugas | File | Kriteria terima |
|---|---|---|---|
| P0.1 | `run_server` panggil `seed()` bila korpus kosong | `app/server.py:192` | Fresh clone + hapus `data/teman_kerja.db` → `/api/v1/laws` mengembalikan 3 dokumen |
| P0.2 | `test_step6.py` pakai `TemporaryDirectory` + `seed()` | `tests/test_step6.py:14` | Hapus DB → tes tetap PASS (bukan `no such table: legal_chunks_fts`) |
| P0.3 | **Persist metadata kurasi ke DB** | `app/db.py:16-34`, `scripts/seed_corpus.py:23-37` | `PRAGMA table_info(legal_chunks)` memuat `verified_at`, `text_version`, `related_decisions`; nilainya bisa dibaca dari API |
| P0.4 | `provider_unavailable` tidak menyamar | `app/rag.py:116-142` | LLM mati → `answer_kind="service_unavailable"`, pesan beda dari `insufficient_evidence`. Tes baru di `test_step3.py` |
| P0.5 | Hapus token `NULL` bypass, tolak token via query string | `app/db.py:90`, `app/server.py:120` | 2 sesi `token IS NULL` di DB lama → verifikasi gagal; `?token=` → 403 |
| P0.6 | **Catatan MK 168/PUU-XXI/2023 pada chunk terdampak** | `data/seeds/uu_6_2023.json` | Chunk Pasal 56, 79, 151, 156 memuat catatan perubahan pasca-putusan 31 Okt 2024 di `content` atau `related_decisions` |

> **P0.3 dan P0.6 adalah pekerjaan hukum, bukan coding.** Kerja kurasi tim di `uu_13_2003.json` (`verified_at`, `text_version`, `related_decisions`) saat ini **dibuang seeder**. 19 chunk UU 6/2023 sama sekali tidak menyebut MK 168 — padahal putusan itu mengubah 21 pasal ([ikhtisar MKRI](https://www.mkri.id/public/content/persidangan/sinopsis/ikhtisar_3724_2192_pdf%20Ikhtisar%20Putusan%20%20168_2023.pdf), [matriks BPK](https://kaltara.bpk.go.id/matriks-perubahan-uu-13-2003-jo-uu-6-2023-pasca-putusan-mk-nomor-168-puu-xxi-2023/)). Ini risiko hukum tertinggi di seluruh proyek.

---

### Sprint P1 — Retrieval yang tahu batasnya (1 minggu)

| ID | Tugas | File | Kriteria terima |
|---|---|---|---|
| P1.1 | Ambang relevansi skor BM25 + abstain | `app/retriever.py:39-52`, `app/rag.py:125` | `"cara membuat kue bolu"`, `"jadwal bola"`, `"cara daftar CPNS"` → `insufficient_evidence`, bukan `grounded_answer` |
| P1.2 | Field weighting `bm25(legal_chunks_fts, 10.0, 5.0, 1.0)` | `app/retriever.py:22` | Judul pasal & topik lebih berbobot daripada isi; MRR tidak turun |
| P1.3 | Leksikon sinonim **data-driven** di JSON, bukan hardcode | `data/lexicon_id.json` (baru) | `"dipecat"` → `phk`, `"gaji"` → `upah`, `"kontrak"` → `pkwt`; mudah diperluas tanpa ubah kode |
| P1.4 | **Perbaiki gold label golden set** | `tests/fixtures/golden_rag.json` | Setiap `expected_chunk_ids` diverifikasi manual; hapus label yang terlalu sempit (mis. `"dipecat sepihak"` mungkin benar menyentuh Pasal 154A) |
| P1.5 | Dokumentasikan recall **apa adanya** | `scripts/evaluate_rag.py` | Laporan menampilkan recall per kategori query (baku vs awam), bukan satu angka agregat |

> **P1.4 wajib lebih dulu dari P1.1-P1.3.** `AGENTS.md` mewajibkan golden set berlabel terverifikasi manual sebelum mengklaim akurasi retrieval. Saat ini label belum diaudit — dan saya sendiri menemukan label yang kemungkinan terlalu sempit saat menguji.

**Angka yang harus dicapai prototype:** recall top-3 pada pertanyaan **baku** ≥ 80% (sudah 100% di golden set lama), pada pertanyaan **awam** ≥ 60% dengan 0 jawaban salah yang lolos sebagai `grounded_answer`. Angka awam sengaja rendah karena batas arsitektur lexical — diakui, bukan ditutupi.

---

### Sprint P2 — Sitasi yang benar-benar mendukung klaim (1 minggu)

| ID | Tugas | File | Kriteria terima |
|---|---|---|---|
| P2.1 | **Cek dukungan klaim leksikal**: setiap kalimat klaim hukum wajib punya overlap token signifikan dengan `content` chunk yang dikutip | `app/rag.py` (modul baru `app/verify.py`) | Kalimat yang tidak didukung → dibuang atau `insufficient_evidence` |
| P2.2 | **Blokir nomor pasal di narasi yang tidak ada di konteks** | `app/rag.py:132` | Regex `Pasal \d+[A-Z]?` di narasi → jika tidak ada di chunk terpilih, jawaban ditolak |
| P2.3 | Hapus `known_backend_gap` dari evaluator | `scripts/evaluate_rag.py:143-159` | A02 & A04 ikut gate; `exit 1` bila false assurance muncul |
| P2.4 | Tes negatif & boundary | `tests/test_step3.py` | Kasus: klaim palsu + ID sah, nomor pasal fiktif, sitasi benar tapi topik salah |

> **P2.1 bukan NLI.** Ini overlap token, jauh lebih lemah dari entailment sejati — tapi menutup celah paling nyata dengan biaya nol dan deterministik. NLI asli masuk product final.

**✅ SELESAI 2026-11-04** (P2.1, P2.2, P2.3, P2.4) — lihat `HANDOFF.md` §12.

Batasan yang **tetap berlaku dan tidak boleh diklaim tertutup**: penilai ini tidak menangkap klaim yang memakai kata dari bukti tetapi **dibalik maknanya**. Contoh yang lolos:

```
Bukti : "Pengusaha wajib membayar uang pesangon ..."
Klaim : "Pengusaha tidak wajib membayar uang pesangon ..."   -> LOLOS
```

Deteksi negasi/entailment sejati memerlukan model NLI (F2). Hal yang sudah tertutup: klaim tanpa sandaran kata pada bukti, dan nomor pasal fiktif di narasi.

---

### Sprint P3 — Kepatuhan FR RAG di dokumen RPL (1 minggu)

| FR | Prioritas | Tugas | Kriteria terima |
|---|---|---|---|
| **FR-003** | Must | Sitasi tampil dengan URL resmi + versi + status verifikasi | Kartu sitasi di UI memuat semua field; P0.3 jadi prasyarat |
| **FR-009** | Could | 2 dari 3 format: ringkasan pasal & panduan langkah | `response_format` di request; format panduan menghasilkan langkah bernomor dari konteks |
| **FR-011** | Must | Katalog pakai `GET /api/v1/laws` saat dibuka | Buka tab Katalog → daftar 3 peraturan tampil **tanpa** mengetik. Saat ini `index.html:55` memanggil `search('')` → "tidak ditemukan" |
| **FR-004** | Could | Sambungkan `documents.py` ke endpoint + tombol unduh (teks/Markdown) | `rag.py` keluarkan `version`+`provenance` → `build_bipartite_draft` menghasilkan `legal_basis` tidak kosong |
| **FR-005** | Should | Safety card: disclaimer + consent sebelum artefak dibuat | UI menampilkan peringatan; consent `false` → `consent_required` |
| **FR-008** | Should | Endpoint ringkasan LBH + unduh | `build_lbh_summary` terjangkau dari UI |

> **FR-004/008 saat ini dead code.** `app/documents.py` tidak pernah diimpor `app/server.py`, dan kontraknya pecah: `documents.py:41` mewajibkan `version`+`provenance` yang tidak pernah dihasilkan `rag.py:134-138`. Dua baris tambahan di `rag.py` membuka nilai dari 201 baris kode yang sudah ditulis dan sudah lulus 9/9 tes.

**FR-010 (panel admin) sengaja tidak masuk prototype.** Lihat §5 — ini gap yang harus diputuskan, bukan diabaikan.

---

## 3. BATASAN PROTOTYPE

Harus dinyatakan terbuka. Menutupinya adalah pelanggaran `AGENTS.md`.

| # | Batasan | Angka / Bukti |
|---|---|---|
| 1 | **Recall bahasa awam rendah** | 43% → 57% setelah perbaikan leksikon; belum cukup untuk produksi |
| 2 | **Tidak ada semantic search** | 0 embedding, FTS5 BM25 saja; sinonim di luar leksikon gagal total |
| 3 | **Korpus sangat sempit** | 3 peraturan, 33 pasal. Satu sistem hukum lengkap berisi ribuan pasal |
| 4 | **Entailment hanya leksikal** | Overlap token, bukan NLI. Kalimat yang mengutip kata yang sama tapi makna berbeda tetap lolos |
| 5 | **FR-010 tidak ada** | Panel admin (Prioritas **Must**) tidak diimplementasi. Pengelolaan korpus via CLI seeder |
| 6 | **Tidak ada autentikasi pengguna** | Anonim saja; `user_id` hardcoded `"anonymous"`; riwayat = token perangkat |
| 7 | **Ekspor draf hanya teks** | NFR-003 menuntut `.docx`/PDF/Google Workspace — tidak terpenuhi |
| 8 | **Evaluasi generation pakai mock** | Faithfulness LLM nyata belum pernah diukur (latency median 0.499 ms = bukan panggilan nyata) |
| 9 | **Tanpa hardening operasional** | Tanpa TLS, rate limit, observability; `Access-Control-Allow-Origin: *` |
| 10 | **Tanpa PII redaction & TTL** | Keluhan dikirim mentah ke provider, disimpan plaintext selamanya |
| 11 | **Status hukum sebagian belum terverifikasi** | MK 168 hanya dicatat per P0.6; belum ada relasi amandemen terstruktur |
| 12 | **Data 2 sesi lama punya `token IS NULL`** | Migrasi P0.5 harus menolaknya, bukan mengizinkannya |

**Cara jujur menyebut prototype ini:** *"RAG leksikal terkurasi untuk 33 pasal ketenagakerjaan, dengan sitasi tervalidasi dan abstain konservatif. Prototype untuk memvalidasi alur dan kontrak data, bukan sistem rujukan hukum."*

---

## 4. RENCANA PRODUCT FINAL

Semua di bawah **tidak perlu** untuk prototype. Urut berdasarkan dampak nyata.

### F1 — Retrieval semantik (dampak tertinggi)

| Komponen | Pilihan | Alasan |
|---|---|---|
| Embedding | BGE-M3 multilingual (1024d) | Kandidat di `docs/RAG_ARCHITECTURE.md:97`; terbukti kuat di bahasa Indonesia |
| Penyimpanan | PostgreSQL + pgvector | Sekaligus memenuhi kebutuhan transaksi & FTS |
| Fusion | Reciprocal Rank Fusion (BM25 + dense) | Standar; tidak butuh skor terkalibrasi |
| Reranker | Cross-encoder multilingual | **Hanya setelah** baseline hybrid terukur |
| Target | Recall@10 ≥ 0.90 pada 50–100 pertanyaan berlabel | Bukan angka karangan — harus diukur |

Leksikon P1.3 tetap dipakai (cheap win), embedding menutup sisa gap.

### F2 — Verifikasi semantik klaim

- NLI model (`indonesian-nli` / multilingual) **atau** LLM-as-judge pada subset.
- Biaya: tiap jawaban butuh 1–3 panggilan tambahan. Harus diukur terhadap latency & biaya.
- Audit manual sampel tetap wajib — NLI tidak menggantikan penilaian manusia untuk keputusan hukum.

### F3 — Korpus & tata kelola hukum

- `legal_provisions` dengan hierarki Bab → Pasal → Ayat (schema di `docs/RAG_ARCHITECTURE.md:163`).
- `document_versions` + `legal_amendments` — relasi UU 13/2003 ↔ UU 6/2023 ↔ MK 168 sebagai data, bukan teks bebas.
- `last_verified_at`, `verified_by`, alur review sebelum publish.
- Ingestion nyata: parser PDF pasal/ayat, bukan chunk JSON manual.
- **Target: tidak ada satu pun pasal yang bisa muncul tanpa status keberlakuan terbaca.**

### F4 — FR-010 Panel Admin (Must, terblokir di prototype)

Tutup gap ini sebelum demo akhir. Minimal: upload → parse → review → publish, dengan audit log. Tanpa ini, salah satu FR-Must tidak terpenuhi.

### F5 — Autentikasi & privasi

- OAuth 2.0 / SSO (NFR-001), token di-hash, header-only.
- Otorisasi per pemilik untuk riwayat, feedback, unduhan.
- Redaksi PII sebelum payload ke provider; TTL & hak hapus (UC11).
- Consent tercatat dengan bukti (UC2), bukan hanya flag boolean.

### F6 — Evaluasi yang mengukur hal nyata

- 50–100 pertanyaan berlabel manual, dipisah: baku / awam / ambigu / di luar ranah.
- Metrik generation dengan **LLM nyata**: faithfulness, citation support, abstention precision/recall.
- Latency p50/p95 dengan provider sungguhan.
- Uji akses lintas akun.

### F7 — Operasional

TLS, rate limit, timeout/retry, structured logging teredaksi, backup & reindex deterministik, corpus snapshot per jawaban.

---

## 5. Keputusan yang dibutuhkan dari tim

Tiga hal ini **bukan keputusan teknis saya**; harus disepakati bersama dosen/tim.

1. **FR-010 dinaikkan ke sprint mana?** Prototype RAG tidak menyentuhnya, tapi statusnya **Must**. Pilihan: (a) tetap Must dan tambah 1 sprint, (b) turunkan ke Should dengan persetujuan dosen, (c) ganti cakupan menjadi "seeding via CLI" yang didokumentasikan. Butuh keputusan eksplisit, bukan diam-diam diabaikan.
2. **NFR-003 (ekspor `.docx`)**: prototype hanya teks. Apakah cukup untuk penilaian, atau perlu satu sprint `python-docx`?
3. **Batas recall yang dapat diterima**: prototype mencapai ~57% pada bahasa awam. Apakah itu cukup untuk demo, dengan catatan terbuka bahwa product butuh embedding?

---

## 6. Ringkasan urutan kerja

```
P0  Fondasi + kebenaran hukum     3 hari   ─┐
P1  Retrieval tahu batas          1 minggu  ├─ PROTOTYPE
P2  Sitasi mendukung klaim        1 minggu  │  (4 sprint)
P3  Kepatuhan FR di UI            1 minggu ─┘
                                              ↓
                              demo + dokumentasi
                                              ↓
F1  Hybrid retrieval (embedding)   ─┐
F2  Verifikasi semantik klaim       │
F3  Korpus & amandemen             ├─ PRODUCT
F4  Panel admin (FR-010)           │
F5  Auth & privasi                 │
F6  Evaluasi nyata                 │
F7  Operasional                   ─┘
```

**Jangan dikerjakan sebelum P2 selesai:** embedding, pgvector, NLI, OAuth, PII redaction, TTL daemon. Semua itu menambah permukaan masalah sebelum masalah intinya (sitasi tidak mendukung klaim) tertutup.
