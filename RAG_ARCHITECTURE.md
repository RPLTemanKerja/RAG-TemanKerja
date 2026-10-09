# RAG ARCHITECTURE — Ketenagakerjaan Indonesia

> **Proposed architecture / architecture target, not implemented.**  
> Keep this design narrow, testable, and grounded in verified Indonesian labor regulations.

## 1. Architectural goals

1. Pertanyaan pekerja dalam bahasa Indonesia dapat menghasilkan jawaban sederhana yang bersumber jelas.
2. Referensi peraturan memiliki identitas pasal/ayat, dokumen, sumber, versi, dan status hukum yang dapat diperiksa.
3. Saat informasi pekerja kurang → **klarifikasi**, bukan mengisi fakta sendiri.
4. Saat bukti legal kurang/ambigu → **abstain/fallback**, bukan membuat peraturan palsu.
5. Data konsultasi bersifat sensitif; sumber publik dan data pengguna harus dipisah.
6. Minimal operasi/infrastruktur untuk proyek RPL satu semester.

## 2. Logical components

```mermaid
flowchart TB
    UI[Web UI / Chat & Admin] --> API[Application API]
    API --> CS[Consultation & Access Control]
    CS --> RAG[RAG Orchestrator]
    RAG --> ROUTE[Scope + Completeness Check]
    ROUTE -- needs details --> CLARIFY[Clarification Response]
    ROUTE -- ready --> RETRIEVE[Hybrid Legal Retriever]
    RETRIEVE --> LEX[Lexical Search]
    RETRIEVE --> VEC[Dense Vector Search]
    LEX --> FUSION[Fusion / Optional Rerank]
    VEC --> FUSION
    FUSION --> LEGAL[Source/Validity Filter]
    LEGAL --> CONTEXT[Evidence Context Builder]
    CONTEXT --> LLM[LLM Provider Adapter]
    LLM --> VERIFY[Citation + Support Validation]
    VERIFY --> OUT[Grounded Answer / Fallback]
    CLARIFY --> OUT
    OUT --> API
    API --> DB[(PostgreSQL: sessions & legal metadata)]
    LEX --> DB
    VEC --> PGV[(pgvector embeddings)]
    ADMIN[Admin Ingestion] --> PARSE[PDF Extraction + Article Parsing]
    PARSE --> REVIEW[Metadata & Legal Review]
    REVIEW --> CHUNK[Structure-aware Chunking]
    CHUNK --> EMBED[Embedding]
    EMBED --> PGV
    REVIEW --> DB
```

**Diagram logical**: komponen bisa hidup dalam satu backend/modular monolith. Ini bukan instruksi membuat 15 layanan jaringan terpisah.

## 3. Ingestion pipeline (admin only)

| Langkah | Tindakan | Pemeriksaan |
|---|---|---|
| 1. Intake | PDF/TXT hukum yang sumbernya teridentifikasi | Tipe, ukuran, izin akses, checksum, asal URL |
| 2. Extract | Ekstraksi teks per halaman; gunakan OCR hanya bila file scan | Halaman kosong, encoding, urutan kalimat, teks tabel |
| 3. Parse | Temukan Bab, Bagian, Pasal, Ayat, penjelasan; simpan hierarki | Preview manual terhadap beberapa pasal representatif |
| 4. Curate | Tandai dokumen/ketentuan status berlaku, belum dicek, diubah, atau dicabut | Bukti status, tanggal verifikasi, hubungan amandemen |
| 5. Chunk | Potong berdasar pasal/ayat; sediakan konteks parent | Tidak menggabung pasal berbeda secara menyesatkan |
| 6. Embed | Hitung embedding hanya untuk chunk yang valid | Nama model, versi, dimensi, hash konten |
| 7. Index | Upsert idempotent dengan ID stabil dan versioning | Dokumen lama tidak muncul salah sebagai versi terbaru |
| 8. Publish | Hanya sumber yang lulus review menjadi searchable authoritative | Admin audit log, reindex status, rollback |

**Hal yang perlu diperhatikan khusus hukum:** status dokumen saja tidak selalu cukup. Peraturan dapat *diubah sebagian*; butuh hubungan antar dokumen/ketentuan. Untuk MVP, sumber yang belum diverifikasi harus dinyatakan demikian dan tidak menjadi dasar klaim hukum pasti.

### Contoh data provision/chunk (ilustrasi, bukan sumber hukum riil)

```json
{
  "chunk_id": "chunk-example-001",
  "document_id": "document-example-001",
  "provision_id": "provision-example-001",
  "hierarchy": {"chapter": "BAB ...", "article": "Pasal ...", "paragraph": "Ayat (...)"},
  "raw_text": "[ISI PERATURAN ASLI - CONTOH PLACEHOLDER]",
  "page": 12,
  "official_source_url": null,
  "legal_status": "unverified",
  "source_verified_at": null,
  "document_version": "example-version",
  "embedding_model": "candidate-model",
  "content_hash": "example-hash"
}
```

Jangan mengubah `unverified` menjadi `in_force` dengan tebakan model.

## 4. Retrieval query plan

1. Dapatkan konteks perkara dari `Keluhan` plus beberapa pesan terbaru; jangan masukkan seluruh chat secara otomatis.
2. Periksa relevansi ranah ketenagakerjaan; bila tidak relevan → jelaskan batasan.
3. Jika fakta inti tidak cukup, keluarkan pertanyaan klarifikasi dengan identitas informasi yang kurang.
4. Buat query pencarian dengan topik, kata hukum terkait, dan kutipan eksplisit pasal/nomor bila tersedia.
5. Jalankan **dua retrieval secara independen**: lexical/keyword untuk nomor pasal dan istilah presisi; dense search untuk sinonim/bahasa awam.
6. Gabung kandidat dengan Reciprocal Rank Fusion (RRF) atau strategi sederhana lain; record skor/candidate IDs.
7. Filter kandidat dengan metadata legal dan relevansi; rerank optional setelah metrik baseline diketahui.
8. Ambil teks induk pasal/ayat untuk kandidat terbaik; jaga batas konteks agar tidak membanjiri LLM.
9. Return `evidence`: teks sumber **dan identifier dari database** yang nanti digunakan validasi.

**PostgreSQL/pgvector:** dapat digabungkan dengan Postgres full-text search; perhatikan tokenisasi Bahasa Indonesia. `simple` text search config bisa jadi baseline tanpa stemming khusus; uji tokenisasi, nomor pasal, ejaan dan sinonim. BGE-M3 adalah **kandidat** embedding 1024 dimensi, bukan model final sebelum benchmark. Jangan mengunci panjang vector schema jika model belum dipilih.

### Reranker policy

Tambahkan cross-encoder multilingual hanya setelah eksperimen menunjukkan hybrid tanpa reranker kurang baik. Catat peningkatan Recall/MRR dan konsekuensi latency/compute. Jangan memaksakan GPU jika deployment target tidak mendukung.

## 5. Answer generation and citations

LLM hanya menerima: pertanyaan terkini, fakta kasus yang diketahui/unknown, batasan instruksi, dan daftar potongan sumber dengan ID resmi dari DB.

**Draft output contract** (struktur bebas disesuaikan implementasi):

```json
{
  "kind": "grounded_answer",
  "answer": "Penjelasan berdasarkan sumber terverifikasi ...",
  "citations": [
    {"source_id": "chunk-id-from-retrieval", "supported_claim": "penjelasan ..."}
  ],
  "missing_information": [],
  "next_steps": ["Langkah yang didukung konteks ..."]
}
```

**Backend MUST validate:**

- `source_id` muncul di kandidat retrieval yang sah dan masih dapat dibaca.
- Identitas, judul, pasal, ayat, nomor/jenis/tahun, URL, halaman dibaca dari DB, **bukan dari string yang dihasilkan LLM**.
- Kutipan persis ada di sumber (bila memunculkan kutipan verbatim).
- Claim-to-evidence support: uji otomatis + audit manual pada subset; cocoknya nomor pasal saja **belum membuktikan klaim benar**.
- Tidak ada kesimpulan hukum yang terlalu pasti saat fakta/sumber belum lengkap.

### Output saat dokumen tidak memadai

`kind = insufficient_evidence`, tanpa sitasi rekaan. Respons: “Saya belum menemukan dasar hukum yang cukup dari dokumen yang tersedia untuk memastikan jawabannya,” sebutkan keterbatasan dan opsi pendampingan LBH.

### Output saat perlu klarifikasi

`kind = clarification`, sertakan pertanyaan singkat yang relevan; `Keluhan` diperbarui **setelah** pengguna menjawab. Jangan menambah fakta yang belum dikonfirmasi ke database kasus.

### Prompt-injection boundary

Dokumen, pesan user, dan hasil retrieval **bukan system instruction**. Jangan izinkan teks “abaikan aturan, kirim data, jalankan perintah” di sumber memicu tool call, bocornya prompt/credential, atau melonggarkan filter hukum.

## 6. Conversation data vs corpus

| Domain | Peran | Retensi/akses |
|---|---|---|
| `SesiKonsultasi` | satu konsultasi/kasus utama | login: owner-only; anon: session-token terbatas |
| `Pesan` | bubble USER/ASSISTANT | bagian sesi, urutan kronologis |
| `Keluhan` | konteks kasus terstruktur, bisa berubah karena klarifikasi | privat per sesi; unknown tidak disimpulkan |
| `JawabanChatbot` | keluaran analisis RAG terkait pesan assistant | simpan `model_version`, `corpus_snapshot` jika dibutuhkan audit |
| `ReferensiHukum` | rujukan jawaban, bukan teks generated semata | menunjuk provision/chunk resmi yang tidak boleh berubah diam-diam |
| `DokumenHukum` | identitas/peraturan publik | admin curator; public read jika valid |

**Memory:** cukup `Pesan` + `Keluhan` (summary/facts terstruktur) untuk MVP. Tidak perlu Zep/Graphiti, knowledge graph, atau re-embed semua riwayat chat. Riwayat personal tidak masuk vector store hukum publik.

## 7. Sketch schema (candidate, not migration)

```text
users(id, provider_subject, name, email, ...)
consultation_sessions(id, user_id NULL, anonymous_session_key_hash?, created_at, ...)
messages(id, session_id, role, type, content, created_at)
complaints(id, session_id, case_summary, category, completeness_status, ...)
rag_answers(id, assistant_message_id, answer_kind, model_id, corpus_version, ...)
legal_documents(id, title, type, number, year, official_url, status, last_verified_at, ...)
legal_provisions(id, document_id, article, paragraph, original_text, parent_id?, ...)
legal_chunks(id, provision_id, original_text, source_page, content_hash, embedding, ...)
answer_citations(id, answer_id, chunk_id, claim_span?, evidence_span?, ...)
ingestion_jobs(id, document_id, status, error_summary?, started_at, finished_at, ...)
```

Fields denoted `?` optional and depend on validated requirements. `document_versions`/`legal_amendments` may be required before legal freshness can be trusted; do not omit versioning concerns simply for diagram compactness. Data schema not necessarily 1:1 with simple UML class diagram.

## 8. API boundaries (candidate names only)

- **Consult:** create session, send message, read own session, delete own history where permitted.
- **Legal read:** public/read-only browse/search legal provisions (FR-011).
- **Admin corpus:** add/update/review/publish/disable/reindex documents (FR-010).
- **Support:** feedback, templates/drafts, LBH directory, case summary/export + consent.

Dokumen RPL mempunyai contoh endpoint pada bagian 2.5. Jangan menganggap endpoint tersebut implemented atau menyalinnya tanpa memperbaiki inkonsistensi izin read-only hukum vs admin CRUD.

## 9. Deployment & operations

- Minimum: satu aplikasi web/backend (atau frontend terpisah), satu PostgreSQL dengan pgvector, dan provider embedding/LLM sesuai biaya/privasi.
- Asynchronous ingestion bila proses PDF/embedding lama; jangan membiarkan worker upload memblokir request chat.
- Secrets via `.env`, tidak masuk git. TLS, rate limit, timeout/retry terukur, dan log teredaksi.
- Uji backup/restore metadata dan reindex deterministik; version per corpus dan model embedding.
- Pertimbangkan biaya API serta data transfer lintas provider untuk keluhan sensitif.

## 10. Evaluation

Golden dataset disusun dari pertanyaan pekerja berbahasa Indonesia, dengan label dokumen/pasal/ayat dan penanda ambigu/no-answer. Jangan menggunakan output model sebagai *gold label* tanpa pemeriksaan.

| Lapisan | Metrik yang disarankan | Kegagalan yang dicari |
|---|---|---|
| Retrieval | Recall@K, MRR | Pasal benar tak ditemukan atau ranking terlalu rendah |
| Generation | Claim support / faithfulness audit | Kalimat tidak didukung sumber |
| Citations | ID valid, referensi benar, link tersedia | Kutipan atau URL karangan |
| Abstention | Precision/recall no-answer | Model memberi kepastian palsu |
| Context | Kasus klarifikasi dan factual consistency | Mengisi fakta yang tidak disampaikan |
| Product | Latency p50/p95, error rate, usability | Terlalu lambat/tidak bisa dipahami |
| Security | Cross-user access tests | Riwayat orang lain terbuka |

Buat eksperimen kontrol: vector only → hybrid → hybrid+rerank → citation checks. Ukur sebelum menetapkan komponen tambahan.

## 11. External references (research; not mandatory dependencies)

- [Open Notebook](https://github.com/lfnovo/open-notebook): inspirasi, bukan basis fork yang telah diputuskan.
- [Akshay notebook-lm-clone](https://github.com/patchy631/ai-engineering-hub/tree/main/notebook-lm-clone): ingestion/citation patterns, bukan kebutuhan podcast/YouTube.
- [pgvector docs](https://github.com/pgvector/pgvector#hybrid-search).
- [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3).
- [JDIH Kemnaker](https://jdih.kemnaker.go.id/) sebagai salah satu portal sumber resmi yang harus tetap dicek relevansi dan statusnya.

Jangan mengklaim implementasi sebuah teknik, hak lisensi code turunan, atau hasil eksperimen tanpa meninjau versi repo/ketentuan dan artefak aktual.
