# REQUIREMENTS, ASSUMPTIONS & OPEN DECISIONS

> RPL document revision 2.0 is the **source of stated requirements**, while decisions from team discussion below are **design proposals unless explicitly confirmed**. This file does not silently rewrite the academic documentation.

## 1. Evidence priority

1. Dokumen RPL baseline yang benar-benar diberikan tim (`docs/DOKUMENTASI_RPL.md`, transkripsi revisi 2.0).
2. Keputusan terbaru yang dikonfirmasi tim/dosen/owner dan tercatat dengan tanggal.
3. Repository/migration/tests aktual untuk status implementasi.
4. Diskusi desain dan video/tutorial → inspirasi/usulan, bukan bukti requirement atau implementasi.

Jika ada konflik, tulis sebagai isu terbuka dengan pemilik keputusan. **Jangan ubah isi baseline tanpa meminta izin.**

## 2. Trace kebutuhan ↔ design proposal

| Requirement | Detail dari dokumen RPL | Design artifact yang disarankan | Status |
|---|---|---|---|
| FR-001 | Teks keluhan bebas | `Pesan`, `Keluhan`, chat input | Belum diverifikasi implementasi |
| FR-002 | RAG interaktif | retrieval → generation + fallback | Belum diverifikasi implementasi |
| FR-003 | Referensi hukum terlacak | `ReferensiHukum`, IDs chunk/provision, citation validator | Belum diverifikasi implementasi |
| FR-004 | Draf aduan export | `TemplateAduan`, `DrafAduan`, generator | Belum diverifikasi implementasi |
| FR-005 | Mode anonim | nullable owner/session limited token | Perlu keputusan consent dan retensi |
| FR-006 | Login opsional | OAuth/SSO integration | Perlu kontrak auth |
| FR-007 | Riwayat akun login | `SesiKonsultasi`, `Pesan` + ACL | Belum diverifikasi implementasi |
| FR-008 | Ringkasan LBH | `RingkasanKasus`, `LembagaBantuanHukum` + explicit consent | Perlu alur ekspor yang aman |
| FR-009 | 3 format jawaban | rendering/format controls; bisa dimulai dari ringkasan | Perlu prioritas MVP |
| FR-010 | Admin memperbarui corpus | admin upload, parsing, review, index jobs | Belum diverifikasi implementasi |
| FR-011 | Browse regulasi mandiri | endpoint read-only hukum untuk publik | Perlu revisi desain izin API |

**NFR awal:** SSO tanpa password lokal; usability 80% target; dokumen kompatibel DOCX/Google Workspace. Jangan menyatakan latency 5 detik sebagai NFR kecuali requirement baru disepakati.

## 3. Confirmed discussion decisions (desain diskusi, bukan code)

- Domain class diagram sengaja sederhana, **13 class**: Pengguna, Administrator, SesiKonsultasi, Pesan, Keluhan, JawabanChatbot, ReferensiHukum, DokumenHukum, TemplateAduan, DrafAduan, RingkasanKasus, LembagaBantuanHukum, UmpanBalik.
- `Pesan` = satu bubble; `Keluhan` = konteks satu masalah utama; klarifikasi disimpan sebagai pesan dan memperbarui konteks keluhan; `JawabanChatbot` = hasil analisis hukum, bukan semua pesan assistant.
- Satu sesi = satu kasus/keluhan utama **untuk desain MVP**; bisa dievaluasi lagi jika user stories mengharuskan lebih dari satu perkara.
- `RAGService` diperlukan sebagai logika/orchestrator **jika implementasi RAG dibangun secara modular** tetapi tidak harus menjadi class dalam diagram UML domain sederhana.
- API model LLM adalah dependensi eksternal. Tidak perlu menjadikannya tabel atau class domain.
- Tujuan presentasi dan penilaian RPL: mudah dipahami tetapi tetap benar secara teknis.

## 4. Architectural recommendations, not final decisions

| Area | Rekomendasi | Cara memutuskan |
|---|---|---|
| Build vs fork | Custom Legal RAG kecil; Open Notebook untuk benchmark | Bandingkan biaya integrasi, izin, stack repo aktual, tests |
| Backend AI | FastAPI | Sesuaikan stack dan kemampuan tim |
| Storage | PostgreSQL + pgvector | Evaluasi kesiapan infra dan kebutuhan persistence |
| Embedding | BGE-M3 multilingual sebagai kandidat | Benchmark data bahasa Indonesia, biaya/dimensi/latensi |
| Retrieval | keyword + vector (RRF), optional reranker | A/B terhadap vector-only |
| Chunking | structure-aware berdasarkan pasal/ayat | Audit parsing PDF dan kualitas retrieval |
| Chat memory | DB pesan + context keluhan | Tes klarifikasi dan biaya prompt |
| LLM model/provider | Adapter agar provider dapat diganti | Bandingkan cost, privacy, model quality |
| Agent / KG | Tidak diadopsi pada MVP | Tambah hanya jika ada requirement dan bukti manfaat |

## 5. Unresolved issues and proposed resolutions

### D-001 — Anonymous access vs required SSO

- **Evidence:** FR-005/FR-006 memperbolehkan akses anonim/login opsional, sedangkan UC2/UC3/UC8 meminta pengguna login.
- **Candidate resolution:** konsultasi umum bisa anonim sesudah persetujuan privasi yang sesuai; akun login diperlukan untuk riwayat tersimpan lintas perangkat; consent terikat anon session atau user account.
- **Needs approval:** batas penyimpanan data anonim, kapan data dihapus, kapan consent diambil.

### D-002 — Answers without a legal reference

- **Evidence:** FR-003 meminta sitasi tiap jawaban; UC5 memiliki alternatif jika hukum tidak ditemukan.
- **Candidate resolution:** jawaban hukum substantif harus didukung sitasi; respons klarifikasi/out-of-scope/insufficient-evidence dapat tanpa sitasi **karena tidak memberikan klaim hukum**, dengan status jawaban eksplisit.
- **Needs approval:** cara wording fallback dan kapan kasus dialihkan ke LBH.

### D-003 — Public legal search vs admin-only API

- **Evidence:** FR-011 menyediakan pencarian regulasi kepada pengguna; contoh API-008 `GET /api/v1/laws` pada bagian 2.5 berlabel admin.
- **Candidate resolution:** browse/search **read-only** tersedia untuk pengguna; create/update/delete/publish hanya untuk admin.
- **Needs approval:** apakah browse diizinkan tanpa login.

### D-004 — Legal validity/versioning

- **Evidence:** basis hukum publik harus dapat diperbarui; beberapa aturan dapat dicabut/diubah.
- **Candidate resolution:** setiap sumber punya origin URL, nomor/tahun/jenis, waktu verifikasi, provenance; dokumentasikan hubungan perubahan/pencabutan hingga level ketentuan bila diketahui; jangan berikan status 'berlaku' jika belum diperiksa.
- **Needs approval:** siapa yang melakukan kurasi dan interval pembaruan sumber.

### D-005 — LBH escalation semantics

- **Evidence:** scope menyebut ekspor/forward, UC9 menyebut persetujuan, tetapi tidak ada kepastian integrasi LBH sebenarnya.
- **Candidate resolution:** MVP menghasilkan ringkasan yang bisa diunduh/dibagikan **oleh pengguna**, bukan mengklaim pengiriman otomatis berhasil. Integrasi outbound ke LBH baru bila tersedia kanal resmi, consent dan konfirmasi penerima.
- **Needs approval:** format, kanal, status pengiriman, retensi.

### D-006 — Testing mismatch

- **Evidence:** 4.1 menarget FR-002/FR-003; 4.2 masih mengandung placeholder hasil; TC-005 expected kosong; TC-004 input > batas max diharapkan diterima; TC-08 menyebut <5 detik tanpa NFR performa.
- **Candidate resolution:** perjelas batas input dan expected behavior; tambahkan pengujian out-of-scope; jangan sertakan kinerja sebagai target tetap jika NFR tidak ditambah; ubah PASS dummy menjadi `Not Run` hingga ada eksekusi.
- **Needs approval:** apakah test performance menjadi requirement tersendiri.

### D-007 — Scope conflict with US-006

- **Evidence:** US-006 menyebut penerusan aduan ke Lapor Kemnaker, bertentangan dengan bagian out-of-scope pelaporan otomatis.
- **Candidate resolution:** rujukan/link panduan atau ekspor saja; bukan direct submission.
- **Needs approval:** revisi/penandaan future work pada user story.

### D-008 — Requirement/use case traceability

- **Evidence:** traceability awal memasangkan FR-010 dengan UC-12, padahal pengelolaan dokumen hukum dijelaskan di UC13; FR-011 belum ada use case; beberapa relasi US/FR perlu dibersihkan.
- **Candidate resolution:** audit semua ID, jangan menambah fitur hanya untuk menutupi misalignment dokumentasi.
- **Needs approval:** versi dokumen RPL berikutnya.

## 6. Decision log template

| ID | Keputusan | Status | Alasan / evidence | Tanggal | Pemilik |
|---|---|---|---|---|---|
| D-001 | Akses anonim dan consent | OPEN | FR-005 vs UC2/3 | — | Tim |
| D-002 | Aturan fallback tanpa sitasi | OPEN | FR-003 vs UC5 | — | Tim |
| D-003 | API browse hukum public read-only | OPEN | FR-011 vs API-008 | — | Tim |
| D-004 | Kontrak sumber & status hukum | OPEN | Kualitas legal RAG | — | Tim |
| D-005 | Mekanisme referral LBH | OPEN | UC9, consent | — | Tim |
| D-006 | Scope dan kriteria performance test | OPEN | Test plan vs NFR | — | Tim |

Ubah `OPEN` menjadi `DECIDED` hanya saat ada keputusan eksplisit; isi tanggal, alasan, dan catatan bila desain berubah.
