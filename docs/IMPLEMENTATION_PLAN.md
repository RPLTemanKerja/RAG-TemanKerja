# IMPLEMENTATION PLAN — Legal RAG MVP

**Status:** Proposed plan; not an implementation progress report.  
**Project:** Chatbot RAG Ketenagakerjaan, RPL-Kelompok 2-2026.  
**Baseline:** FR-001–FR-011 dalam dokumen RPL revisi 2.0.

## 0. Prinsip pelaksanaan

- Utamakan **vertical slice** yang berjalan dan bisa diuji dibanding banyak fitur setengah matang.
- Urutan wajib: **sumber hukum tepercaya → retrieval yang dapat diukur → jawaban tersitasi → chat terintegrasi → fitur tambahan**.
- Pertahankan Must: FR-001, FR-002, FR-003, FR-010, FR-011. Fitur Should/Could dikembangkan berdasarkan kapasitas tim dan keputusan prioritas.
- Tiap tahap punya demo, hasil tes, dan catatan ketidakpastian. Tidak ada metrik klaim tanpa eksperimen.
- Pekerjaan frontend, backend, dan dokumen RPL dapat paralel setelah kontrak data disepakati.

## 1. Tahapan dan acceptance criteria

| Tahap | Lingkup kerja | Deliverable minimal | Selesai bila… |
|---|---|---|---|
| P0 — Audit & kontrak | Inventaris kode aktual; tetapkan stack; tutup konflik anonim/consent/rujukan; pilih satu domain awal (mis. PHK) | Architecture decisions, kontrak input/output, daftar regulasi target | Tim memahami apa yang ada vs usulan; konflik krusial diputuskan |
| P1 — Corpus legal | Kumpulkan dokumen hukum dari sumber resmi; verifikasi metadata; parser PDF; segmentasi pasal/ayat; admin review sebelum publish | Records `legal_documents`, `legal_provisions`, chunk; hasil preview parser | Setiap contoh pasal bisa ditelusuri ke dokumen/halaman asli |
| P2 — Retrieval baseline | Embedding, penyimpanan vector; query semantic; keyword search; fusion sederhana | API/CLI `search_law`; log kandidat sumber | Evaluasi retrieval tanpa LLM berjalan pada query uji berlabel |
| P3 — Grounded QA | Adapter LLM; prompt fakta+pasal; structured output; citation validation; fallback | Endpoint RAG menghasilkan jawaban + ref terverifikasi | Tidak mengarang ID/URL sumber; case tanpa bukti menghasilkan fallback |
| P4 — Chat & privacy | Sesi dan Pesan; Keluhan terstruktur; klarifikasi; anon opsional; kontrol akses | Konsultasi web end-to-end | Klarifikasi memperbarui kasus; isolasi data pengguna lulus tes |
| P5 — Admin & browse | Admin upload/update/invalidate sumber; cari regulasi untuk pengguna | Panel/endpoint admin; API read-only search publik sesuai scope | Dokumen baru diproses tanpa ubah source; tidak membocorkan hak admin |
| P6 — Fitur sekunder | Draf aduan, ringkasan LBH, feedback, format jawaban | Prototipe fitur sesuai prioritas | Download/preview/consent/feedback bekerja dengan data uji |
| P7 — Evaluasi & dokumentasi | Black-box, retrieval, citation, access control, user evaluation bila ada | Hasil tes riil, error log, RTM RPL diperbarui | Semua klaim hasil memiliki evidence; defect terbuka dicatat |

**Catatan:** Tabel ini bukan jadwal tanggal. Sesuaikan scope dan urutan paralel dengan kapasitas tim satu semester.

## 2. Vertical slice pertama (sangat dianjurkan)

**Contoh satu kategori awal:** PHK (topik awal usulan; pilih bersama tim). Pertanyaan: “Saya di-PHK tanpa surat, langkah apa yang bisa saya lakukan?”

1. Admin memasukkan 3–10 dokumen yang relevan **dan telah ditinjau sumber/statusnya** (angka hanya ukuran eksperimen awal, bukan jumlah wajib).
2. Parser menghasilkan pasal dan ayat dengan link balik ke PDF sumber.
3. Sistem menyimpan embedding dari unit hukum yang masuk akal.
4. Query mengembalikan Top-K pasal (dengan skor) **tanpa LLM**.
5. LLM membuat jawaban hanya dari konteks terpilih, atau meminta klarifikasi.
6. Backend memverifikasi setiap `source_id` yang dikutip dan menolak identitas pasal tak dikenal.
7. Frontend menampilkan jawaban + judul dokumen, pasal, dan tautan bukti.
8. Pengujian: keluhan valid, ambigu, kosong, di luar topik, dan pasal tidak tersedia.

**Jangan langsung membangun seluruh UI/CRUD sebelum retrieval dasar berfungsi.**

## 3. Modul yang disarankan (konseptual, BUKAN nama folder aktual)

- `ingestion`: validasi upload, ekstraksi PDF, parsing hierarki hukum, chunking, embedding/reindex.
- `legal_corpus`: metadata regulasi, status/versi, referensi pasal, penelusuran sumber.
- `retrieval`: lexical search, vector search, RRF, optional rerank, evidence filtering.
- `rag`: analisis pertanyaan, klarifikasi, prompt/context builder, LLM adapter, verification/fallback.
- `consultation`: sesi, pesan, keluhan terstruktur, izin/riwayat.
- `documents`: template dan draf aduan (fase sekunder).
- `referrals`: direktori LBH dan ringkasan/ekspor dengan consent (fase sekunder).
- `admin`: pengelolaan corpus dan feedback.

Bila repository sudah mempunyai struktur sendiri, **ikuti struktur itu** dan cocokkan tanggung jawabnya. Tidak perlu menciptakan folder ini secara otomatis.

## 4. Kontrak data minimum (draft; finalkan setelah audit repo)

### Request konsultasi

```json
{
  "session_id": null,
  "message": "Saya di-PHK tanpa surat, bagaimana langkahnya?",
  "response_format": "summary"
}
```

### Response konsultasi (contoh bentuk, BUKAN response aktual)

```json
{
  "session_id": "example-session-id",
  "assistant_message": "Informasi awal ...",
  "answer_kind": "grounded_answer",
  "needs_clarification": false,
  "citations": [
    {
      "source_id": "example-source-id",
      "document_id": "example-document-id",
      "article": "Pasal (contoh)",
      "source_url": "https://example.invalid/official-source",
      "verified_in_corpus": true
    }
  ]
}
```

`answer_kind` usulan: `grounded_answer`, `clarification`, `insufficient_evidence`, `out_of_scope`. **Saat tidak ada bukti, jangan isi sitasi palsu agar memenuhi FR-003 secara kosmetik.** Tidak ada URL contoh yang boleh dianggap sumber hukum nyata.

## 5. Experiments / quality gates

| Gate | Baseline | Perbaikan bila perlu | Evidensi wajib |
|---|---|---|---|
| G1 Retrieval | Dense/vector only | + lexical hybrid/RRF | Recall@K, MRR pada pertanyaan berlabel |
| G2 Context | Chunk pasal | + parent context/ayat terdekat | Contoh hasil untuk pasal panjang/terpotong |
| G3 Ranking | Hybrid | + reranker (optional) | Perubahan metrik vs latency pada data yang sama |
| G4 Grounding | LLM memakai Top-K | Validasi sitasi + cek dukungan klaim | Sampel jawaban dan hasil audit manual |
| G5 Abstention | Fallback tanpa source | Kalibrasi threshold dan klarifikasi | Kasus negative/out-of-scope; tingkat false assurance |
| G6 Security | Isolasi sesi & auth | Review log, consent dan data retention | Test akses ID orang lain gagal |

Untuk dataset uji awal, usulan **50–100 pertanyaan** berlabel jika waktu memungkinkan; mulai dari 15–25 untuk smoke tests. Jumlah tersebut **target eksperimen**, bukan requirement dokumen atau capaian yang telah diukur.

## 6. Minimal automated tests

- Parser tidak menghilangkan nomor pasal/ayat dan hubungan ke dokumen induk.
- Input kosong/terlalu panjang ditangani sesuai batas yang **disepakati**, bukan angka dadakan.
- Keluhan ambigu memicu klarifikasi; fakta yang belum diketahui tetap `unknown`.
- Pertanyaan di luar topik tidak menghasilkan klaim hukum palsu.
- Retrieval tidak mengembalikan dokumen dinonaktifkan/tidak terverifikasi sebagai otoritas valid.
- Jawaban dengan `source_id` tidak dikenal ditolak atau menjadi fallback.
- Tidak ada leakage cross-user/cross-session.
- Pengguna biasa tidak boleh memodifikasi basis hukum; admin terautentikasi boleh.
- Mock LLM agar unit tests tidak melakukan panggilan provider berbayar.

## 7. Out of scope / jangan dibangun dulu

Podcast, TTS, YouTube/audio ingestion, knowledge graph chat-memory, multi-agent autonomous search, pelaporan resmi otomatis ke instansi, layanan pengacara langsung, native mobile, dan pipeline scraping hukum otomatis tanpa kurasi.

## 8. Progres — isi hanya berdasarkan bukti

| Tahap | Status awal | Bukti |
|---|---|---|
| P0–P4, P6–P7 (RAG Chatbot) | **Done (prototipe)** | 15/15 tes PASS (`test_step1..14` + `test_documents`), Holdout Recall@3 `1.000`, Dev Recall@3 `0.940`, metadata kurasi + MK 168/PUU-XXI/2023, cache sadar versi, hybrid RRF, HTTP LLM adapter, `complaint_state`, guard negasi/tabel, rate limit |
| P5 (FR-010 Panel Admin Web), NFR-001 (SSO), NFR-003 (`.docx`) | **Deferred / Team Decision** | Di luar slice RAG Chatbot; seeding via CLI `scripts/seed_corpus.py` tersedia |

**Cara update:** isi status `Not started / In progress / Done / Blocked`, tanggal, PR/commit/test report. Jangan memasukkan status Done hanya karena tertulis di plan.

## 9. Next action untuk coding agent

1. Audit repo + baseline RPL.
2. Putuskan stack aktual dan masalah requirement paling memengaruhi coding (anonim/consent, source validation, akses browse hukum).
3. Buat satu vertical slice `document → pasal → search → citations` dengan dummy data hukum **yang jelas berlabel contoh** dan dataset terverifikasi untuk uji nyata.
4. Rekam hasil eksperimen sebelum menambah reranker/agent/DB baru.
