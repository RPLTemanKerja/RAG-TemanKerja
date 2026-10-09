# HANDOFF — Chatbot RAG Ketenagakerjaan

> **Status:** Dokumen konteks dan rancangan awal, **bukan bukti fitur sudah dibangun**.  
> **Tanggal konteks:** 9 Oktober 2026.  
> **Sumber baseline:** `Proyek RPL (1).md` — *Dokumentasi Proyek Perangkat Lunak*, RPL-Kelompok 2-2026, revisi 2.0 (salin/rujuk berkas tersebut dari repository; sesuaikan path jika berbeda).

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
