# HANDOFF — Chatbot RAG Ketenagakerjaan

> **Status:** Vertical Slice Selesai & Teruji (P0 - P4 MVP dasar).
> **Tanggal konteks:** 9 Oktober 2026.
> **Vertical slice verified:** 9 Oktober 2026 — 5 milestone selesai, tests 1–5 PASS.

## 0. Vertical Slice Selesai & Teruji (9 Okt 2026)

5 milestone (P0–P4 MVP dasar), 8 commits (`fa98134` → `51e43a9`):

1. **P0/P1 Corpus** — SQLite + FTS5, seed PP 35/2021 (11 chunks): `app/db.py`, `scripts/seed_corpus.py`, `data/seeds/pp_35_2021.json`.
2. **P2 Retrieval** — FTS5 BM25 + query sanitizer: `app/retriever.py` (endpoints `GET /api/v1/laws`, `/api/v1/laws/search`).
3. **P3 Grounded QA** — backend citation reconciliation `[CITED_CHUNKS:]`, honest fallback tanpa sitasi palsu: `app/rag.py`.
4. **P4 Chat & privacy** — guest-first session (UUID, `user_id=anonymous`), history per-session: `app/server.py` (`POST /api/v1/chat`, `GET /api/v1/sessions/:id`).
5. **P4 UI** — single-page chat + katalog regulasi, `localStorage tk_sid`: `app/static/index.html`.

Test verification (run `python3 tests/test_stepN.py`, semua exit 0):
| Test | Hasil |
|---|---|
| 1. seed + FTS search (pesar, kompensasi PKWT, SP3) | PASS |
| 2. retriever BM25 (out-of-scope → kosong, noisy → Pasal 52) | PASS |
| 3. RAG (fallback, anti citation-tampering, e2e) | PASS |
| 4. API chat, history, validasi empty, 404 | PASS |
| 5. static UI serving + API regression | PASS |

Closed decisions:
- **D-001 Guest-first UUID localStorage** — tanpa login; `tk_sid` di browser, `sessions.user_id='anonymous'`.
- **D-002 Honest fallback tanpa fake citations** — bukti lemah → `insufficient_evidence` + saran LBH/serikat, sitasi tak dikenal ditolak.
- **D-003 Public read-only regulation search** — `GET /api/v1/laws/search` publik; belum ada admin CRUD (P5 next).

Cara menjalankan:
```
python3 scripts/seed_corpus.py
python3 app/server.py
# buka http://127.0.0.1:8000 di browser
```
Stack: stdlib only (sqlite3, ThreadingHTTPServer); LLM via `nine-api` CLI (`ag/gemini-3.8-flash-high`). Next: P5 admin corpus CRUD + auth, P6 draf aduan/ringkasan LBH, P7 evaluasi metrik.

## 1. Ringkasan dan tujuan

Proyek mata kuliah Rekayasa Perangkat Lunak: **Aplikasi Website Berbasis Chatbot RAG untuk Menjembatani Kesenjangan Akses Keadilan Tenaga Kerja**.

Aplikasi membantu pekerja memahami masalah ketenagakerjaan dengan bahasa sederhana, mengajukan klarifikasi, menemukan **referensi hukum yang dapat ditelusuri**, menyusun draf aduan, serta menyiapkan ringkasan untuk rujukan LBH. Ini adalah **alat informasi dan persiapan dokumen**, bukan pengganti pengacara dan bukan kanal pengajuan resmi otomatis ke Kemnaker.

**Pengguna:** pekerja (termasuk non-serikat), admin/pengelola; LBH adalah mitra eksternal. 

**Scope dokumen:** chatbot RAG hukum ketenagakerjaan; database peraturan; draf PDF/DOCX; ringkasan ekspor/rujukan ke LBH; web responsif. **Di luar scope:** konsultasi pengacara secara langsung di aplikasi, pelaporan resmi otomatis, hukum non-ketenagakerjaan, native mobile.

## 2. Requirement resmi yang harus dijaga

| ID | Inti requirement | Prioritas di dokumen |
|---|---|---|
| FR-001 | Input keluhan teks bebas | Must |
| FR-002 | Chatbot berbasis RAG, relevan terhadap keluhan | Must |
| FR-003 | Referensi pasal/peraturan yang dapat ditelusuri | Must |
| FR-004 | Generate draf aduan untuk diekspor | Could |
| FR-005 | Akses anonim tanpa registrasi | Should |
| FR-006 | Registrasi/login opsional | Could |
| FR-007 | Riwayat konsultasi bagi akun login | Could |
| FR-008 | Ringkasan terstruktur untuk rujukan LBH | Should |
| FR-009 | Pilihan format jawaban (ringkasan/langkah/decision tree) | Could |
| FR-010 | Admin dapat memperbarui dokumen hukum/RAG | Must |
| FR-011 | Pencarian regulasi secara mandiri | Must |

NFR awal: SSO/OAuth 2.0 tanpa password lokal; target usability 80% memahami jawaban/decision tree; kompatibilitas dokumen DOCX/Google Workspace. Periksa versi sumber sebelum mengubah prioritas atau cakupan.

## 3. Kesepahaman model/domain dari percakapan

Versi **class diagram sederhana (13 class)** menjadi baseline diskusi, bukan schema DB final:

1. `Pengguna` — akun pekerja (opsional untuk sesi anonim).
2. `Administrator` — pengelola dokumen, template, LBH, feedback.
3. `SesiKonsultasi` — satu sesi percakapan dan kasus utama.
4. `Pesan` — **setiap bubble** dari USER/ASSISTANT; termasuk pertanyaan/jawaban klarifikasi.
5. `Keluhan` — **konteks inti masalah**, diperbarui dari beberapa pesan; bukan setiap bubble.
6. `JawabanChatbot` — hasil analisis hukum yang terkait dengan pesan assistant; berbeda dari tampilan bubble.
7. `ReferensiHukum` — pasal/ayat/rujukan pendukung jawaban.
8. `DokumenHukum` — sumber peraturan hukum.
9. `TemplateAduan` — pola surat.
10. `DrafAduan` — draf hasil konsultasi; dapat diedit/dikonfirmasi/unduh.
11. `RingkasanKasus` — kronologi/isu/dasar hukum yang disiapkan untuk LBH.
12. `LembagaBantuanHukum` — direktori tujuan rujukan.
13. `UmpanBalik` — penilaian/koreksi pengguna atas jawaban.

Relasi domain yang dirancang: akun `0..1` per sesi (mendukung anonim); sesi berisi banyak pesan; satu sesi membahas satu **keluhan utama** untuk MVP; jawaban hukum terhubung ke referensi; sesi dapat menghasilkan draf dan ringkasan kasus. Kardinalitas final perlu diuji pada use case.

**Penting:** `RAGService` adalah **service implementasi**, bukan API model eksternal dan tidak wajib tampil di class diagram domain. Service boleh ada dalam kode walaupun tidak digambar pada UML sederhana. Jangan menyamakan entity, UI component, database table, dan service.

## 4. Arah teknis yang direkomendasikan — BELUM DIIMPLEMENTASIKAN

**Opsi utama:** RAG khusus hukum secara modular, alih-alih fork penuh Open Notebook.

- Backend AI: Python + FastAPI (pilihan awal, bukan keputusan repo yang sudah diverifikasi).
- Database: PostgreSQL + `pgvector` (candidate); `legal_documents`, `legal_provisions`, `legal_chunks`, `answer_citations`, `ingestion_jobs` sebagai **usulan**, bukan tabel eksisting.
- Embedding kandidat: multilingual BGE-M3, benchmark terhadap alternatif yang lebih ringan; tidak menganggap hasil sudah optimal.
- Pencarian: lexical/keyword + dense vector; gabung hasil (mis. RRF); reranking hanya setelah baseline diuji.
- Pemrosesan dokumen: ekstrak PDF → pertahankan struktur bab/pasal/ayat → chunk berbasis struktur → simpan asal, versi, lokasi sumber, status hukum, embedding.
- Inferensi: validasi ruang lingkup → konteks sesi/keluhan → klarifikasi jika kurang data → retrieval → cek sumber → LLM API → verifikasi sitasi/dukungan klaim → jawaban atau fallback.
- Memory: simpan pesan asli dan konteks keluhan terstruktur dalam database; tidak perlu Zep/knowledge graph pada MVP.
- Sumber hukum: utamakan dokumen resmi/JDIH, beserta metadata status keberlakuan dan riwayat perubahan; jangan klaim peraturan terbaru tanpa verifikasi.
- Tunda fitur podcast/TTS/YouTube ingestion, multi-agent, Graph RAG, CRAG kompleks, dan banyak infrastruktur tambahan.

Lihat `docs/RAG_ARCHITECTURE.md` untuk detail rancangan dan `docs/IMPLEMENTATION_PLAN.md` untuk urutan pengerjaan.

## 5. Referensi riset dan keputusan fork

- [Open Notebook (lfnovo)](https://github.com/lfnovo/open-notebook): proyek open source berlisensi MIT; dapat dipelajari/fork. Bukan diputuskan sebagai foundation produksi.
- [NotebookLM clone di AI Engineering Hub](https://github.com/patchy631/ai-engineering-hub/tree/main/notebook-lm-clone): referensi modularisasi ingestion, chunk/citation, memory, bukan stack wajib. Hindari menyalin ketergantungan eksternal/fitur podcast yang tidak dibutuhkan.
- Video RAG oleh Aishwarya Srinivasan: https://youtu.be/v0ynfDPpe4E — konsep pola retrieval lanjutan.
- Video KodeKloud: https://youtu.be/_HQ2H_0Ayy0 — baseline RAG sederhana.
- [pgvector](https://github.com/pgvector/pgvector), [BGE-M3](https://huggingface.co/BAAI/bge-m3).

**Keputusan kerja sementara:** gunakan repo open source sebagai bahan belajar/benchmark; bangun vertical slice Legal RAG yang kecil dulu. Jangan fork penuh tanpa bukti biaya adaptasinya lebih rendah.

## 6. Ketidaksesuaian yang HARUS dikonfirmasi, bukan diasumsikan selesai

1. FR-005 memperbolehkan anonim, tetapi UC2/UC3/UC8 dalam sumber mensyaratkan login; desain akses/consent untuk tamu belum konsisten.
2. FR-003 menginginkan sitasi pada setiap jawaban; UC5 mempunyai jalur tanpa sumber hukum. Usulan: jawaban **substantif hukum** wajib tersitasi, sedangkan fallback harus terang-terangan menyatakan sumber tidak cukup dan tidak mengarang pasal.
3. FR-011 adalah pencarian regulasi bagi pengguna, tetapi contoh `GET /api/v1/laws` di dokumen diberi autentikasi Admin saja. Pisahkan endpoint publik read-only dari admin CRUD saat desain API final.
4. FR-010 seharusnya terkait UC13, sedangkan traceability awal dokumen menunjuk UC12; periksa juga tautan FR-004/UC13 dan beberapa US/FR yang tidak cocok.
5. Scope menolak pelaporan resmi otomatis ke Kemnaker, tetapi US-006 masih meminta fitur itu; tetap di luar MVP sampai disepakati revisi scope.
6. Test plan 4.1 fokus FR-002/FR-003, test cases 4.2 masih memuat placeholder hasil `PASS`, `TC-005` expected result kosong, `TC-004` menulis input melewati maksimum justru harus diterima, dan target 5 detik belum diturunkan dari NFR. **Jangan melaporkan tes sudah lolos.**
7. `Token_SSO` tercatat sebagai data requirement; **jangan simpan access token mentah jangka panjang sebagai atribut profil** tanpa rancangan keamanan. Simpan ID provider/sub dan session/token seperlunya dengan pengamanan.
8. Perlu kebijakan versi/berlaku sebagian, pencabutan, perubahan pasal, dan cara melacak sumber hukum saat corpus diperbarui.

Lihat `docs/REQUIREMENTS_AND_DECISIONS.md` untuk daftar terstruktur.

## 7. Status sebenarnya dan langkah lanjut

**Yang ada:** dokumen RPL revisi 2.0, konsep class diagram sederhana, pilihan arsitektur RAG, rancangan pengujian awal, referensi proyek open-source.

**Yang belum diverifikasi/dibangun dari percakapan:** isi repositori sebenarnya, framework/frontend aktual, skema database, model embedding yang dipilih, endpoint yang berjalan, deployment, evaluation dataset, akurasi sitasi, hasil tes. Jangan mengklaim sudah ada.

**Langkah saat agent baru masuk:**

1. Baca `AGENTS.md`, `handoff.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/RAG_ARCHITECTURE.md`, `docs/REQUIREMENTS_AND_DECISIONS.md`, serta dokumen RPL baseline jika tersedia.
2. Inspeksi repository secara read-only: struktur file, manifest, branch/status git, README, test/config yang ada. Catat faktanya; **jangan mengarang path**.
3. Laporkan apa yang sudah ada vs yang baru usulan; tunjukkan risiko/perbedaan dengan baseline.
4. Mulai dari ingestion kecil dan retrieval yang dapat diuji **sebelum** integrasi seluruh UI, kecuali diminta lain.
5. Jangan menambah tool/dependency/agent tanpa alasan dan persetujuan perubahan ruang lingkup.

## 8. Definisi keberhasilan MVP RAG

- Beberapa regulasi terverifikasi dapat diproses menjadi pasal/ayat dengan metadata sumber yang utuh.
- Query berbahasa Indonesia mengembalikan bagian hukum relevan; hasil retrieval bisa ditinjau terpisah dari LLM.
- Jawaban yang memberikan klaim hukum menyertakan referensi yang benar-benar ada pada corpus; backend memvalidasi identitas sitasi.
- Bila konteks kasus kurang, chatbot mengajukan klarifikasi; bila bukti hukum lemah, chatbot menyatakan keterbatasan dan tidak mengarang.
- Sesi/privasi pengguna tidak bocor lintas akun atau antar-sesi.
- Ada dataset evaluasi berlabel dan laporan metrik nyata, bukan angka target yang diklaim sebagai hasil.

**Instruksi untuk sesi lanjutan:** Lanjutkan dari status riil repository. Jangan ulang pembahasan arsitektur dari nol kecuali ada bukti baru. Prioritaskan keakuratan hukum, sitasi, privasi, dan kesederhanaan implementasi.
