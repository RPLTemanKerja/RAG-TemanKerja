# Dokumentasi Proyek Akhir RPL — RPL-Kelompok 2-2026

> **Transkripsi Markdown** dari dokumen RPL-Kelompok 2-2026 (PDF asli 35 halaman, tidak disimpan di repo).
> Transkripsi ini disediakan agar isi dokumen dapat dicari, di-*diff*, dan ditautkan dari
> dokumen lain di repository. Bila terjadi perbedaan, **PDF tetap menjadi acuan**.
>
> Bagian yang di dalam PDF masih berupa *placeholder template* (teks instruksi yang belum
> diisi) ditandai eksplisit dengan `[PLACEHOLDER]` — bukan dihilangkan, agar jarak antara
> dokumen dan implementasi tetap terlihat.

---

## Lembar Sampul

| Field | Isi |
|---|---|
| Instansi | Universitas Padjadjaran — FMIPA — Program Studi Teknik Informatika |
| Judul Dokumen | Aplikasi Website Berbasis Chatbot RAG untuk Menjembatani Kesenjangan Akses Keadilan Tenaga Kerja |
| Jenis Dokumen | Dokumentasi Proyek |
| Nomor Dokumen | RPL-Kelompok 2-2026 |
| Nomor Revisi | 2.0 |
| Nama File | RPL-Kelompok 2-2026.docx |
| Tanggal Penerbitan | 23 September 2026 |
| Unit Penerbit | Program Studi Teknik Informatika |
| Jumlah Halaman | `<jumlah halaman termasuk cover>` `[PLACEHOLDER]` |

### Data Pengusul dan Dosen Pengampu

| Nama | Jabatan | Tanggal | NPM |
|---|---|---|---|
| Sulthan Muhammad Hizbullah Saripudin | Ketua | 9 September 2026 | 140810240053 |
| M Abdan Nur Falah | Anggota | 9 September 2026 | 140810240023 |
| Ibnu Zaidan Akbar | Anggota | 9 September 2026 | 140810240043 |
| Nadya Happy Siahaan | Anggota | 9 September 2026 | 140810240068 |
| Muhammad Rafif Widyadhana | Anggota | 9 September 2026 | 140810240083 |

**Dosen Pengampu:** Dr. Mira Suryani, S.Pd., M.Kom. — 9 September 2026

---

## Catatan Sejarah Perbaikan

| Versi | Tanggal | Penyunting | Perbaikan |
|---|---|---|---|
| 1.0 | 9 September 2026 | Abdan, Nadya | Mengisi Requirements |
| 1.1 | 23 September 2026 | Abdan, Sulthan | Revisi prioritas, 1.7, dan 1.8 |
| 2.0 | 30 September 2026 | Abdan, Nadya, Ibnu, Rafif, Sulthan | Pengisian UML |
| 3.0 | 7 Oktober 2026 | Abdan, Nadya, Ibnu | Pengisian 4.1 dan 4.2 |

> ⚠️ **Inkonsistensi tercatat:** sampul menyebut "Nomor Revisi 2.0" dengan tanggal
> penerbitan 23 September 2026, tetapi riwayat di atas mencatat versi 3.0 pada
> 7 Oktober 2026. Metadata sampul belum diperbarui.

---

## Pengantar

`[PLACEHOLDER]` — seluruh bagian Pengantar masih berisi teks instruksi template:

- **Ringkasan Isi Dokumen:** *"Jelaskan isi dokumen dan bagaimana dokumen merepresentasikan proses Waterfall."*
- **Tujuan Penulisan, Aplikasi, dan Fungsi Dokumen:** *"Jelaskan tujuan aplikasi dan fungsi dokumen sebagai baseline/acuan pengembangan."*
- **Referensi:** *"Cantumkan buku, jurnal, standar, dokumentasi teknologi, website, dan sumber lain yang digunakan."*
- **Daftar Singkatan:** *"Cantumkan istilah/singkatan yang digunakan, misalnya RPL, SRS, UML, API, ERD, UI, UX, RTM."*

---

# 1. REQUIREMENTS / ANALISIS KEBUTUHAN

## 1.1 Business Context

Peraturan ketenagakerjaan di Indonesia sudah tersedia secara memadai dari sisi regulasi, namun
tingkat kepatuhan terhadap hak pekerja di lapangan masih rendah. Dari 148 juta pekerja di
Indonesia, sekitar 87% belum ternaungi oleh serikat pekerja yang biasanya membantu mereka
mengenali hak dan dasar hukum yang berlaku. Akibatnya, ketika hak mereka dilanggar (misalnya
eksploitasi jam kerja atau upah tidak dibayar), mereka kesulitan merangkai argumen hukum atau
menyusun aduan formal secara mandiri.

Solusi yang tersedia saat ini adalah adanya serikat pekerja, kanal laporan Kemnaker, dan pencarian
informasi mandiri di internet. Akan tetapi solusi tersebut memiliki keterbatasan yaitu jangkauan yang
tidak merata, sifat satu arah tanpa konsultasi interaktif, serta bahasa hukum yang rumit dan tidak
dilengkapi template solusi siap pakai.

Tujuan pengembangan proyek ini adalah membangun aplikasi website berbasis chatbot
Retrieval-Augmented Generation (RAG) yang menjembatani kesenjangan akses keadilan bagi tenaga
kerja, dengan cara memberikan konsultasi interaktif berbasis dokumen hukum, referensi pasal yang
relevan dengan keluhan pengguna, draf dokumen aduan yang dapat langsung digunakan, serta
membuka jalur tindak lanjut ke Lembaga Bantuan Hukum bagi kasus yang membutuhkan
pendampingan lebih lanjut.

## 1.2 Stakeholder dan Karakteristik Pengguna

| Stakeholder | Peran | Kebutuhan dan Karakteristik |
|---|---|---|
| Pekerja (Non-Serikat) | User / Pengguna Utama | Mayoritas awam terhadap istilah hukum; membutuhkan bahasa sederhana, format ringkas (ringkasan pasal/panduan bertahap), akses mudah dari perangkat mobile, dan opsi anonimitas karena sensitifnya isu ketenagakerjaan (takut dampak ke pekerjaan). |
| Lembaga Bantuan Hukum (LBH) | Mitra / Konsultan | Membutuhkan data keluhan yang sudah terstruktur dan disertai referensi hukum agar proses triase/pendampingan lanjutan lebih efisien; mengutamakan kerahasiaan data klien. |
| Kementerian Ketenagakerjaan | Regulator | Sumber basis data regulasi (RAG); berpotensi sebagai penerima forward laporan pelanggaran berat. |
| Developer Sistem / Admin | Pengelola | Bertanggung jawab memperbarui database dokumen hukum agar chatbot tetap akurat, serta menjaga infrastruktur/server tetap berjalan. |

## 1.3 Scope dan Batasan

**Termasuk dalam scope:**

- Chatbot interaktif berbasis RAG untuk menjawab pertanyaan/keluhan seputar hak ketenagakerjaan.
- Fitur generate draf dokumen/template surat aduan berdasarkan hasil konsultasi.
- Basis data referensi hukum ketenagakerjaan (UU, Permenaker, dsb.) sebagai sumber RAG.
- Opsi ekspor/forward hasil konsultasi yang telah terstruktur ke pihak LBH.
- Antarmuka berbasis website yang responsif untuk akses mobile dan desktop.

**Tidak termasuk dalam scope:**

- Layanan konsultasi hukum langsung oleh pengacara di dalam sistem (dilakukan oleh LBH di luar sistem).
- Proses pelaporan resmi ke Kemnaker atau instansi hukum lain (sistem hanya menyediakan draf/rujukan, bukan pengiriman otomatis ke instansi).
- Penanganan kasus hukum di luar ranah ketenagakerjaan (mis. pidana, perdata umum).

**Batasan:**

- **Teknis:** akurasi jawaban chatbot bergantung pada kelengkapan dan pembaruan basis dokumen hukum (RAG); sistem tidak menggantikan nasihat hukum profesional.
- **Platform:** aplikasi berbasis web, belum mencakup versi aplikasi native mobile pada iterasi awal.
- **Data:** basis data hukum terbatas pada peraturan ketenagakerjaan tingkat nasional yang tersedia secara publik pada saat pengembangan.
- **Waktu:** pengembangan mengikuti jadwal mata kuliah Rekayasa Perangkat Lunak (satu semester).
- **Sumber daya:** dikembangkan oleh tim mahasiswa (5 orang) tanpa tenaga hukum profesional in-house, sehingga validasi konten hukum bergantung pada masukan LBH sebagai mitra.

## 1.4 Kebutuhan Fungsional

| ID | Nama Requirement | Deskripsi | Prioritas |
|---|---|---|---|
| FR-001 | Input Keluhan Pengguna | Sistem harus menyediakan form/chat input bagi pengguna untuk memasukkan cerita/keluhan ketenagakerjaan dalam bentuk teks bebas. | Must |
| FR-002 | Chatbot Konsultasi Interaktif (RAG) | Sistem harus mampu memberikan respons berbasis dokumen hukum (RAG) yang relevan terhadap keluhan yang diinput pengguna, dan dapat diverifikasi menghasilkan minimal satu referensi pasal yang sesuai. | Must |
| FR-003 | Referensi Dasar Hukum | Setiap jawaban chatbot harus disertai kutipan/rujukan pasal atau peraturan sumber yang dapat ditelusuri pengguna. | Must |
| FR-004 | Generate Draf Dokumen Aduan | Sistem harus dapat menghasilkan draf surat/dokumen aduan berdasarkan hasil percakapan, yang dapat diunduh oleh pengguna dalam format siap pakai (mis. PDF/DOCX). | Could |
| FR-005 | Mode Akses Anonim | Sistem harus menyediakan opsi penggunaan tanpa registrasi akun (anonim) bagi pengguna yang tidak nyaman mendaftar dengan email/nomor HP. | Should |
| FR-006 | Registrasi & Login Opsional | Sistem harus menyediakan opsi pendaftaran akun bagi pengguna yang ingin menyimpan riwayat konsultasi. | Could |
| FR-007 | Riwayat Percakapan | Sistem harus menyimpan riwayat percakapan pengguna yang login, dan dapat diakses kembali pada sesi berikutnya. | Could |
| FR-008 | Ekspor Data Terstruktur ke LBH | Sistem harus dapat menyusun ringkasan keluhan beserta referensi hukum ke dalam format terstruktur yang dapat diteruskan/diekspor ke pihak LBH. | Should |
| FR-009 | Pemilihan Format Jawaban | Sistem harus memungkinkan pengguna memilih format keluaran jawaban (mis. ringkasan pasal, panduan langkah-demi-langkah, atau decision tree), sesuai preferensi. | Could |
| FR-010 | Pembaruan Basis Data Hukum (Admin) | Sistem harus menyediakan panel admin yang memungkinkan pembaruan/penambahan dokumen hukum ke dalam basis data RAG tanpa mengubah kode aplikasi. | Must |
| FR-011 | Pencarian Regulasi | Sistem harus menyediakan fitur pencarian mandiri terhadap dokumen/pasal hukum ketenagakerjaan di luar alur chatbot, bagi pengguna yang ingin menelusuri langsung. | Must |

## 1.5 Kebutuhan Non-Fungsional

| ID | Kategori | Deskripsi | Kriteria Terukur |
|---|---|---|---|
| NFR-001 | Security | Keamanan autentikasi pengguna menggunakan standar protokol SSO. | Proses login mematuhi protokol OAuth 2.0 tanpa menyimpan password secara lokal. |
| NFR-002 | Usability | Pemahaman bahasa hukum oleh pengguna awam. | 80% pekerja memahami hasil decision tree dan balasan chatbot tanpa panduan eksternal. |
| NFR-003 | Compatibility | Kemampuan generate template untuk dapat diakses di aplikasi lain. | Dokumen keluhan (template) yang di-generate kompatibel dengan format .docx atau ekspor Google Workspace. |

> ⚠️ **Catatan transkripsi:** hanya 3 NFR yang didefinisikan. Tidak ada NFR untuk
> performance, reliability, availability, atau maintainability.

## 1.6 Data Requirements

| Data ID | Nama Data | Atribut Utama | Sumber/Keterangan |
|---|---|---|---|
| DATA-001 | Akun Pengguna | ID_User, Nama, Email, Token_SSO | Diperoleh dari provider SSO saat pengguna login. |
| DATA-002 | Input Keluhan | ID_Keluhan, Teks_Masalah, Kategori_Pohon_Keputusan | Diinput oleh pekerja sesuai alur Case 1 (Teks) atau Case 2 (Decision Tree). |
| DATA-003 | Referensi Aturan | ID_Dokumen, Judul_Aturan, Pasal, Isi_Teks | Database aturan ketenagakerjaan tingkat nasional. |
| DATA-004 | Dokumen Template | ID_Template, Tujuan_Pihak (Atasan/LBH), File_Ekspor | Dihasilkan dari fitur template generation. |

## 1.7 User Story

| ID | User Story | Priority | Related Requirement |
|---|---|---|---|
| US-001 | Sebagai pekerja, saya ingin masuk ke aplikasi dengan mudah menggunakan login SSO agar tidak perlu mengingat sandi baru. | Must | FR-005 |
| US-002 | Sebagai pekerja, saya ingin langsung menceritakan masalah ketenagakerjaan saya dalam teks dan mendapatkan pasal aturan yang sesuai, agar saya dapat menggunakannya sebagai dasar argumen pembelaan diri (Case 1). | Must | FR-002, FR-003 |
| US-003 | Sebagai pekerja yang bingung mendeskripsikan masalah, saya ingin dibimbing dengan pertanyaan pilihan (Decision Tree) agar mendapatkan ruang lingkup hukum yang tepat (Case 2). | Must | FR-009 |
| US-004 | Sebagai pekerja, saya ingin melihat daftar seluruh aturan hukum terkait secara lengkap, agar saya memiliki bahan referensi mandiri yang valid dan terpercaya. | Must | FR-003, FR-011 |
| US-005 | Sebagai pekerja, saya ingin mencetak draf aduan otomatis yang ditujukan untuk HRD/Atasan atau LBH, agar saya memiliki dokumen formal yang siap digunakan tanpa perlu menyusun dari awal. | Must | FR-008 |
| US-006 | Sebagai masyarakat, saya ingin aduan saya bisa langsung diteruskan ke kanal Lapor Kemnaker agar segera ditindaklanjuti. | Could | FR-008 |

> ⚠️ **Inkonsistensi tercatat:** US-001, US-003, dan US-005 berprioritas **Must**,
> sedangkan FR induknya (FR-006, FR-009, FR-004) berprioritas **Could**. US-006
> (forward ke Lapor Kemnaker) juga bertentangan dengan bagian 1.3 yang menyatakan
> pelaporan resmi di luar scope.

## 1.8 Use Case / Requirements Model

### Use Case Diagram

`[GAMBAR]` Diagram use case dengan dua aktor: **Pengguna** dan **Administrator**.

**Aktor Pengguna** — use case: Melakukan Autentikasi via SSO (meng-*include* Autentikasi),
Mengakses Riwayat Konsultasi (di-*extend* Menghapus Riwayat Konsultasi), Mengirimkan Keluhan
(meng-*include* Menyetujui Pemrosesan Data; di-*extend* Menjawab Pertanyaan Klarifikasi),
Membaca Jawaban dan Referensi Hukum (meng-*include* Mengakses Panduan Langkah demi Langkah;
di-*extend* Menyampaikan Umpan Balik dan Menyiapkan Ringkasan Kasus), Menyusun dan Mengunduh
Draf Aduan, Melihat Berkas Aturan Hukum.

**Aktor Administrator** — use case: Mengelola Dokumen Hukum, Mengelola Templat Aduan,
Mengelola Data Lembaga Rujukan, Memeriksa Laporan Kesalahan Jawaban.

### Use Case Description

#### UC1: Melakukan Autentikasi via SSO

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna membuka aplikasi dan belum terautentikasi.
- **Main Flow:** (1) Pengguna memilih opsi login SSO. (2) Sistem mengarahkan ke halaman autentikasi SSO. (3) Pengguna memasukkan kredensial yang valid. (4) Sistem memverifikasi kredensial. (5) Sistem berhasil memproses login dan menampilkan halaman utama.
- **Alternative/Exception:** 3a. Kredensial SSO Tidak Valid → sistem menampilkan pesan kesalahan autentikasi, pengguna diminta mencoba kembali atau menggunakan akun lain.
- **Postcondition:** Pengguna berhasil masuk ke dalam sistem dengan status terautentikasi.

#### UC2: Menyetujui Pemrosesan Data

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna telah melakukan login SSO.
- **Main Flow:** (1) Sistem menampilkan persetujuan pemrosesan data pribadi dan riwayat konsultasi. (2) Pengguna membaca ketentuan privasi. (3) Pengguna menekan tombol setuju. (4) Sistem menyimpan bukti persetujuan pengguna.
- **Alternative/Exception:** 3a. Pengguna Menolak Persetujuan → sistem menampilkan pemberitahuan bahwa fitur utama chatbot/konsultasi tidak dapat digunakan tanpa persetujuan data; pengguna dikembalikan ke menu utama dengan akses terbatas.
- **Postcondition:** Persetujuan pemrosesan data pengguna berhasil dicatat oleh sistem.

#### UC3: Mengirimkan Keluhan

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna telah terautentikasi (UC1) dan menyetujui pemrosesan data (UC2).
- **Main Flow:** (1) Pengguna memasukkan teks keluhan ketenagakerjaan pada kolom input. (2) Pengguna menekan tombol kirim. (3) Sistem memproses input keluhan menggunakan basis pengetahuan RAG.
- **Alternative/Exception:** 1a. Input Keluhan Kurang Jelas → sistem memicu UC4 untuk meminta detail tambahan. 2a. Input Teks Kosong → sistem menampilkan peringatan agar pengguna mengisi teks keluhan.
- **Postcondition:** Keluhan pengguna berhasil terkirim dan diproses oleh mesin RAG.

#### UC4: Menjawab Pertanyaan Klarifikasi

- **Actor:** Pengguna / Pekerja
- **Precondition:** Sistem membutuhkan informasi tambahan dari keluhan yang dikirimkan (UC3).
- **Main Flow:** (1) Sistem mengajukan pertanyaan klarifikasi spesifik. (2) Pengguna memberikan jawaban atau informasi tambahan. (3) Sistem memperbarui konteks keluhan untuk pencarian jawaban.
- **Alternative/Exception:** 2a. Pengguna Melewati Klarifikasi → pengguna memilih untuk tidak menjawab; sistem memproses jawaban berdasarkan informasi awal seadanya.
- **Postcondition:** Konteks masalah pengguna menjadi lebih spesifik dan siap untuk analisis RAG.

#### UC5: Membaca Jawaban dan Referensi Hukum

- **Actor:** Pengguna / Pekerja
- **Precondition:** Sistem selesai memproses keluhan dari UC3 atau UC4.
- **Main Flow:** (1) Sistem menampilkan jawaban atas keluhan beserta pasal/referensi hukum yang relevan. (2) Pengguna membaca konten jawaban dan rujukan aturan.
- **Alternative/Exception:** 1a. Dokumen/Pasal Rujukan Tidak Ditemukan → sistem menampilkan jawaban umum dan menyarankan untuk menghubungi lembaga rujukan (UC8).
- **Postcondition:** Pengguna mendapatkan pemahaman hukum terkait kasus ketenagakerjaannya.

#### UC6: Mengakses Panduan Langkah demi Langkah

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna sedang berada di halaman jawaban konsultasi (UC5).
- **Main Flow:** (1) Pengguna memilih menu/tombol panduan penanganan. (2) Sistem menyusun dan menampilkan langkah-langkah konkret penyelesaian masalah (misal: penyelesaian bipartit/tripartit).
- **Alternative/Exception:** 1a. Panduan Langkah Tidak Tersedia → sistem menginformasikan bahwa langkah rinci belum tersedia dan memberikan rekomendasi umum.
- **Postcondition:** Pengguna memperoleh panduan alur tindakan hukum yang perlu diambil.

#### UC7: Menyusun dan Mengunduh Draf Aduan

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna telah melakukan konsultasi dan ingin membuat surat resmi.
- **Main Flow:** (1) Pengguna memilih opsi buat draf aduan. (2) Sistem mengomposisi draf aduan berdasarkan templat (UC14) dan data konsultasi. (3) Pengguna meninjau draf aduan. (4) Pengguna mengunduh draf aduan dalam format dokumen (PDF/DOCX).
- **Alternative/Exception:** 3a. Pengguna Mengubah Isian Draf → pengguna menyunting variabel pada draf sebelum mengunduh; sistem memperbarui pratinjau dokumen.
- **Postcondition:** File draf aduan resmi berhasil diunduh ke perangkat pengguna.

#### UC8: Melihat Informasi Rujukan Bantuan Hukum

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna telah terautentikasi (UC1).
- **Main Flow:** (1) Pengguna mengakses menu Rujukan Bantuan Hukum. (2) Sistem menampilkan daftar Lembaga Bantuan Hukum (LBH) atau instansi terkait. (3) Pengguna memilih LBH yang diinginkan.
- **Alternative/Exception:** 2a. Data Lembaga Rujukan Kosong → sistem menampilkan pesan bahwa belum ada mitra LBH yang terdaftar untuk wilayah tersebut.
- **Postcondition:** Pengguna mendapatkan informasi kontak dan lokasi LBH yang sesuai.

#### UC9: Menyiapkan Ringkasan Kasus

- **Actor:** Pengguna / Pekerja, LBH (Eksternal)
- **Precondition:** Pengguna memilih untuk meneruskan kasus ke LBH pada UC8 dengan persetujuan pengguna.
- **Main Flow:** (1) Pengguna memberikan konfirmasi/persetujuan untuk membagikan data. (2) Sistem merangkum poin-poin penting riwayat konsultasi. (3) Sistem membuat ringkasan kasus dan meneruskannya/menyediakannya untuk pihak LBH Eksternal.
- **Alternative/Exception:** 1a. Pengguna Membatalkan Persetujuan → proses pembagian data dibatalkan; ringkasan kasus tidak dikirimkan ke pihak LBH Eksternal.
- **Postcondition:** Ringkasan kasus siap diakses/diterima oleh LBH Eksternal.

#### UC10: Mengakses Riwayat Konsultasi

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna telah terautentikasi (UC1) dan pernah melakukan konsultasi sebelumnya.
- **Main Flow:** (1) Pengguna membuka menu riwayat konsultasi. (2) Sistem menampilkan daftar sesi konsultasi terdahulu. (3) Pengguna memilih salah satu riwayat untuk dibaca kembali.
- **Alternative/Exception:** 2a. Riwayat Konsultasi Kosong → sistem menampilkan pesan bahwa belum ada sesi konsultasi yang tersimpan.
- **Postcondition:** Pengguna dapat melihat kembali seluruh percakapan dan solusi hukum terdahulu.

#### UC11: Menghapus Riwayat Konsultasi

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna sedang berada di halaman riwayat konsultasi (UC10).
- **Main Flow:** (1) Pengguna memilih satu atau beberapa riwayat konsultasi. (2) Pengguna menekan tombol hapus. (3) Sistem menampilkan konfirmasi penghapusan. (4) Pengguna mengonfirmasi. (5) Sistem menghapus data riwayat dari basis data.
- **Alternative/Exception:** 4a. Pengguna Membatalkan Penghapusan → pengguna menekan tombol batal; data riwayat tetap tersimpan.
- **Postcondition:** Riwayat konsultasi yang dipilih berhasil dihapus dari sistem secara permanen.

#### UC12: Menyampaikan Umpan Balik

- **Actor:** Pengguna / Pekerja
- **Precondition:** Pengguna telah membaca jawaban dari chatbot (UC5).
- **Main Flow:** (1) Pengguna memilih opsi beri umpan balik. (2) Pengguna memberikan rating dan/atau catatan evaluasi jawaban. (3) Pengguna menekan tombol kirim. (4) Sistem menyimpan umpan balik untuk bahan evaluasi.
- **Alternative/Exception:** 3a. Pengguna Mengirim Umpan Balik Kosong → sistem meminta pengguna mengisi setidaknya rating bintang sebelum mengirim.
- **Postcondition:** Umpan balik tersimpan di dalam log sistem untuk diperiksa administrator (UC16).

#### UC13: Mengelola Dokumen Hukum

- **Actor:** Administrator
- **Precondition:** Administrator telah terautentikasi di portal admin.
- **Main Flow:** (1) Administrator mengunggah, memperbarui, atau menghapus berkas/basis pengetahuan hukum (UU, PP, Perpu). (2) Sistem memproses pencetakan vektor (embedding) RAG. (3) Sistem menyimpan perubahan basis data hukum.
- **Alternative/Exception:** 1a. Format Dokumen Tidak Sesuai → sistem menolak berkas yang diunggah dan menampilkan pesan format file tidak didukung (misal: harus PDF/TXT).
- **Postcondition:** Basis pengetahuan hukum pada RAG berhasil diperbarui.

#### UC14: Mengelola Templat Aduan

- **Actor:** Administrator
- **Precondition:** Administrator telah terautentikasi di portal admin.
- **Main Flow:** (1) Administrator membuka menu manajemen templat aduan. (2) Administrator menambah, menyunting, atau menghapus struktur templat draf aduan. (3) Sistem menyimpan perubahan templat.
- **Alternative/Exception:** 2a. Variabel Templat Rusak/Tidak Valid → sistem memberikan peringatan bahwa sintaks/tag variabel pada templat salah.
- **Postcondition:** Templat draf aduan yang digunakan pada UC7 berhasil diperbarui.

#### UC15: Mengelola Data Lembaga Rujukan

- **Actor:** Administrator
- **Precondition:** Administrator telah terautentikasi di portal admin.
- **Main Flow:** (1) Administrator menambah, mengedit, atau menghapus data LBH/mitra rujukan (nama, alamat, kontak). (2) Sistem memperbarui direktori lembaga rujukan.
- **Alternative/Exception:** 1a. Data Wajib Belum Lengkap → sistem menampilkan peringatan untuk melengkapi field wajib (seperti nomor telepon/email LBH).
- **Postcondition:** Daftar rujukan bantuan hukum pada UC8 berhasil diperbarui.

#### UC16: Memeriksa Laporan Kesalahan Jawaban

- **Actor:** Administrator
- **Precondition:** Administrator telah terautentikasi di portal admin.
- **Main Flow:** (1) Administrator melihat daftar laporan kesalahan/umpan balik dari pengguna (UC12). (2) Administrator meninjau detail ketidaksesuaian jawaban RAG. (3) Administrator menandai laporan sebagai terverifikasi atau ditindaklanjuti.
- **Alternative/Exception:** 1a. Belum Ada Laporan Kesalahan → sistem menampilkan tabel kosong dengan keterangan belum ada laporan baru.
- **Postcondition:** Administrator memperoleh wawasan untuk penyesuaian dokumen hukum (UC13) atau pengoptimalan RAG.

### Activity Diagram

`[GAMBAR]` Alur: Mulai → Login SSO dan baca kebijakan privasi → Setuju pemrosesan data? (Tidak → Selesai) → Pilih menu (Riwayat aduan / Konsultasi baru / Keluar) → Pilih arah keluhan → (Pilihan template: Jawab pertanyaan template → Pertanyaan selesai?) atau (Lainnya: Tulis keluhan dan validasi → Informasi lengkap? Tidak → Pertanyaan klarifikasi) → Decision tree tentukan kategori keluhan → Cari dokumen hukum dengan RAG → Sumber hukum memadai? (Tidak → Tampilkan keterbatasan dan rujukan bantuan profesional) → Tampilkan jawaban dan referensi hukum → Umpan balik opsional → Lanjutkan ke LBH? (Ya → Generate draf aduan untuk LBH → Tinjau dan sunting draf → Konfirmasi draf? Belum → kembali ke Tinjau; Batal → Simpan ke riwayat) → Tampilkan kontak LBH, unduh draf, simpan ke riwayat → Selesai.

**Narasi:** Penggunaan aplikasi diawali ketika pengguna membuka aplikasi, kemudian membaca batasan layanan dan kebijakan privasi. Setelah menyetujui ketentuan tersebut, pengguna dapat menyampaikan keluhan melalui chatbot. Selanjutnya, sistem mengevaluasi kelengkapan informasi yang diberikan. Jika informasi masih kurang, sistem mengajukan pertanyaan klarifikasi. Setelah data dianggap memadai, sistem menelusuri dokumen hukum yang relevan dan menghasilkan jawaban berikut referensinya. Pengguna kemudian dapat memilih untuk menyusun draf aduan atau memperoleh rujukan ke LBH. Pada pilihan pembuatan draf, pengguna perlu meninjau dan mengonfirmasi isi dokumen sebelum mengunduhnya. Jika pengguna memerlukan pendampingan, sistem dapat menyusun ringkasan kasus setelah persetujuan diperoleh.

---

# 2. DESIGN / PERANCANGAN

## 2.1 Arsitektur Perangkat Lunak

`[PLACEHOLDER]` — bagian ini masih berisi teks instruksi template:

> *"Jelaskan architectural pattern, komponen, hubungan antar-komponen, technology stack, dan alasan keputusan arsitektur."*

**Kosong.** Tidak ada diagram maupun narasi arsitektur. Untuk desain arsitektur aktual dan target,
lihat [`RAG_ARCHITECTURE.md`](RAG_ARCHITECTURE.md).

## 2.2 Rancangan UI/UX

`[PLACEHOLDER]` — masih berisi teks instruksi template:

> *"Jelaskan user flow/navigasi dan sertakan wireframe/low-fidelity. High-fidelity dapat ditambahkan bila tersedia."*

**Kosong.** Untuk pemetaan navigasi aktual vs rencana, lihat [`NAVIGATION.md`](NAVIGATION.md).

## 2.3 UML Design

`[GAMBAR]` Diagram yang tersedia: **Class Diagram**, **Sequence Diagram**, **Activity Diagram**
(diulang dari bagian 1.8), dan **Deployment Diagram**.

### Class Diagram (13 kelas)

| Kelas | Atribut | Metode |
|---|---|---|
| Pengguna | idUser: UUID, nama: String, email: String | lihatRiwayat() |
| Administrator | idAdmin: UUID, nama: String, email: String | — |
| SesiKonsultasi | idSesi: UUID, waktuMulai: DateTime, waktuSelesai: DateTime, status: String | tambahPesan(), selesaikan(), hapus() |
| Pesan | idPesan: UUID, isi: Text, pengirim: String, tipe: String, waktuKirim: DateTime | — |
| Keluhan | idKeluhan: UUID, ringkasanMasalah: Text, kategori: String, statusKelengkapan: String | perbaruiKonteks(), tandaiLengkap() |
| JawabanChatbot | idJawaban: UUID, textRingkasan: String, formatJawaban: String, dibuatPada: DateTime | — |
| ReferensiHukum | idReferensi: UUID, nomorPasal: String, isiPasal: Text | — |
| DokumenHukum | idDokumen: UUID, judul: String, nomor: String, jenis: String, tahun: Integer, sumber: String | — |
| TemplateAduan | idTemplate: UUID, namaTemplate: String, tujuanPihak: String, isiTemplate: Text | ubahTemplate() |
| DrafAduan | idDraf: UUID, isiDraf: Text, status: String, dibuatPada: DateTime | ubahIsi(), konfirmasi(), unduh() |
| RingkasanKasus | idRingkasan: UUID, kronologi: Text, isuUtama: Text, dasarHukum: Text, dibuatPada: DateTime | — |
| LembagaBantuanHukum | idLBH: UUID, nama: String, alamat: String, kontak: String | — |
| UmpanBalik | idFeedback: UUID, rating: Integer, catatan: Text, status: String, dibuatPada: DateTime | tandaiDitindaklanjuti() |

**Relasi:** Pengguna memiliki 0..* SesiKonsultasi; SesiKonsultasi berisi 1..* Pesan dan membahas 1
Keluhan serta diringkas menjadi 0..1 RingkasanKasus; Pesan memuat 1 JawabanChatbot; JawabanChatbot
didukung 1..* ReferensiHukum yang berasal dari 1..* DokumenHukum; DrafAduan menggunakan TemplateAduan
dan dikelola Administrator; RingkasanKasus dirujuk ke LembagaBantuanHukum; Administrator mengelola
DokumenHukum, TemplateAduan, dan memeriksa UmpanBalik.

> **Catatan:** `RAGService` tidak muncul sebagai kelas domain — sesuai keputusan bahwa RAG adalah
> logika/orkestrasi, bukan entitas. Lihat [`REQUIREMENTS_AND_DECISIONS.md`](REQUIREMENTS_AND_DECISIONS.md) §3.

### Sequence Diagram — SEQ-001/SEQ-002

`[GAMBAR]` Judul: *"Mengirim Keluhan s.d. Membaca Jawaban RAG (UC3, UC4, UC5)"*.

Lifeline: Pengguna → Frontend (Web UI) → API Backend → Database → RAG Engine → Vector DB (Basis
Dokumen Hukum) → LLM (Model Bahasa).

Alur: `kirimKeluhan(teksKeluhan)` → `POST /keluhan(teksKeluhan)` → `simpanKeluhan(teksKeluhan)` →
`idKeluhan` → `prosesKeluhan(idKeluhan, teksKeluhan)` → `evaluasiKelengkapanInformasi()` →
`cariDokumenRelevan(query)` → `daftarDokumenHukum[]` → `generateJawaban(query, daftarDokumenHukum)`
→ `jawabanDenganReferensi` → `hasilJawaban(jawaban, referensiPasal)` → `response(jawaban,
referensiPasal)` → `tampilkanJawabanDanReferensi()`.

**Catatan pada diagram:** jika informasi belum lengkap (UC4), sistem meminta klarifikasi sebelum
melanjutkan ke retrieval; jika dokumen relevan tidak ditemukan (UC5-1a), sistem mengembalikan
jawaban umum dan menyarankan rujukan LBH (UC8).

### Deployment Diagram

`[GAMBAR]` Node dan artefak:

| Node | Artefak |
|---|---|
| «device» Client Device (Client Environment) | «artifact» Web Browser |
| «processor» Web Application Server (Backend Infrastructure) | «artifact» WebApp Controller, «artifact» Document Generator |
| «processor» AI & RAG Server (Backend Infrastructure) | «artifact» RAG Orchestrator, «artifact» Text Embedder |
| «processor» Database Server (Backend Infrastructure) | «artifact» Relational DB, «artifact» Vector DB |
| «processor» LLM Provider (External Cloud) | «artifact» LLM API |

**Protokol:** Client ↔ Web App: HTTPS. Web App ↔ AI & RAG Server: REST API. AI & RAG Server ↔
Database: TCP/IP (Vector Search). Web App ↔ Database: TCP/IP (SQL). AI & RAG Server ↔ LLM Provider:
HTTPS.

> ⚠️ **Catatan transkripsi:** diagram ini menggambarkan 4 tier terpisah dengan Vector DB
> tersendiri. Implementasi aktual adalah **satu proses Python + satu file SQLite tanpa Vector
> DB**. Lihat [`../HANDOFF.md`](../HANDOFF.md) dan [`ROADMAP.md`](ROADMAP.md).

## 2.4 Database Design / ERD

`[GAMBAR]` ERD dengan tabel: Pengguna, SesiKonsultasi, Pesan, Keluhan, RingkasanKasus,
JawabanChatBot, ReferensiHukum, DokumenHukum, DrafAduan, TemplateAduan, Administrator, UmpanBalik,
LembagaBantuanHukum.

Contoh atribut kunci: `SesiKonsultasi(idSesi UUID PK, idUser UUID FK, waktuMulai DATETIME,
waktuSelesai DATETIME, status VARCHAR)`; `Pesan(idPesan UUID PK, idSesi UUID FK, isi TEXT, pengirim
VARCHAR, tipe VARCHAR, waktuKirim DATETIME)`; `DokumenHukum(idDokumen UUID PK, judul VARCHAR, nomor
VARCHAR, jenis VARCHAR, tahun INT, sumber VARCHAR)`; `ReferensiHukum(idReferensi UUID PK, idJawaban
UUID FK, nomorPasal VARCHAR, isiPasal TEXT)`.

> ⚠️ **Cacat ERD yang tercatat saat transkripsi:**
> 1. `ReferensiHukum` memuat `PK idReferensi` **dan** `FK idReferensi` sekaligus, serta `FK idJawaban` ganda.
> 2. Arah FK terbalik pada beberapa relasi: `DokumenHukum` menyimpan `FK idReferensi`,
>    `TemplateAduan` menyimpan `FK idDraf` + `FK idAdmin`, `LembagaBantuanHukum` menyimpan
>    `FK idRingkasan` — tabel induk menunjuk tabel anak.
> 3. `ReferensiHukum` menyimpan `nomorPasal` dan `isiPasal` sebagai teks bebas, bukan menunjuk
>    entitas pasal/chunk. Implementasi aktual justru lebih benar (menyimpan `chunk_id`).

## 2.5 API Design

| ID API | Method & Endpoint | Input & Output | Autentikasi | Keterangan |
|---|---|---|---|---|
| API-001 Autentikasi Login | POST `/api/v1/auth/sso` | req: `sso_token`; res: `access_token`, `user_data` | Publik | Memvalidasi token SSO pengguna dan mengembalikan token akses. |
| API-002 Kirim Keluhan RAG | POST `/api/v1/consultations` | req: `complaint_text`, `is_anon`; res: `consultation_id`, `bot_reply`, `refs` | Publik / Pekerja | Memproses keluhan dengan RAG dan mengembalikan jawaban lengkap dengan sitasi. |
| API-003 Get Riwayat Konsultasi | GET `/api/v1/consultations/{user_id}` | req: `user_id` (URL); res: `consultations` (array) | Pekerja | Mengambil riwayat percakapan pengguna yang sudah login. |
| API-004 Hapus Riwayat | DELETE `/api/v1/consultations{id}` | req: `id` (URL); res: `status`, `message` | Pekerja | Menghapus riwayat konsultasi tertentu secara permanen. |
| API-005 Generat Draft Aduan | POST `/api/v1/documents/generate` | req: `consultation_id`, `recipient`; res: `document_url`, `status` | Pekerja | Membuat file draf aduan berdasarkan riwayat sesi. |
| API-006 Eskalasi ke LBH | POST `/api/v1/escalations/lbh` | req: `consultation_id`, `consent`; res: `escalation_id`, `status` | Pekerja | Meneruskan data ringkasan keluhan dengan referensi ke LBH. |
| API-007 Kirim Umpan Balik | POST `/api/v1/feedbacks` | req: `consultation_id`, `rating`; res: `feedback_id`, `message` | Publik / Pekerja | Menerima rating atau koreksi akurasi jawaban chatbot. |
| API-008 Get Daftar Dokumen | GET `/api/v1/laws` | req: —; res: `laws` (array) | Admin | Menampilkan seluruh dokumen regulasi di sistem. |
| API-009 Tambah Dokumen | POST `/api/v1/laws` | req: `title`, `text`, `category`; res: `law_id`, `embed_status` | Admin | Menyimpan dokumen baru dan memproses embedding RAG. |
| API-010 Perbarui Dokumen | PUT `/api/v1/laws/{law_id}` | req: `title`, `text`; res: `law_id`, `status` | Admin | Memperbarui isi dokumen hukum yang sudah ada. |
| API-011 Hapus Dokumen | DELETE `/api/v1/laws/{law_id}` | req: `law_id` (URL); res: `status`, `message` | Admin | Menghapus dokumen dan vector embedding-nya. |
| API-012 Kelola Template Aduan | PUT `/api/v1/templates/{id}` | req: `id` (URL), `format_data`; res: `template_id`, `status` | Admin | Mengedit isi dari template draf aduan. |
| API-013 Get Laporan Kesalahan | GET `/api/v1/feedbacks/reports` | req: —; res: `reports` (array) | Admin | Menampilkan umpan balik/laporan kesalahan untuk dievaluasi. |

> ⚠️ **Inkonsistensi tercatat:** API-008 (`GET /api/v1/laws`) diberi label **Admin**, padahal
> FR-011 mewajibkan pencarian regulasi **untuk pengguna**. Lihat
> [`REQUIREMENTS_AND_DECISIONS.md`](REQUIREMENTS_AND_DECISIONS.md) D-003.

## 2.6 Traceability Awal

| Requirement | Use Case | Design Artifact | Catatan |
|---|---|---|---|
| FR-001 | UC-03, UC-04 | SEQ-001, CLASS-001 | Input keluhan dan klarifikasi |
| FR-002 | UC-04, UC-05 | SEQ-002, CLASS-002 | Alur RAG (retrieval → generate) |
| FR-003 | UC-05 | SEQ-002, CLASS-003 | Kutipan pasal/sumber |
| FR-004 | UC-07, UC-13 | SEQ-003, CLASS-004 | Draf aduan dan templat |
| FR-005 | Belum ada | Belum ada | Tidak ada use case; lihat catatan di bawah |
| FR-006 | UC-01 | SEQ-004 | Login via SSO |
| FR-007 | UC-02, UC-10 | SEQ-005, CLASS-005 | Persetujuan data dan riwayat |
| FR-008 | UC-08, UC-09 | SEQ-006, CLASS-006 | Ringkasan kasus ke LBH |
| FR-009 | UC-06 | SEQ-007 | Panduan langkah/decision tree |
| FR-010 | UC-12 | SEQ-008, CLASS-003 | Kelola dokumen hukum (admin) |
| FR-011 | Belum ada | Belum ada | Tidak ada use case |
| NFR-001 | UC-01 | SEQ-004 | OAuth 2.0 |
| NFR-002 | UC-05, UC-06 | UI-001 | Diukur lewat user evaluation (4.5) |

> ⚠️ **Inkonsistensi tercatat:** FR-010 dipasangkan dengan UC-12, padahal pengelolaan dokumen
> hukum dijelaskan di UC13. FR-005 dan FR-011 belum punya use case. Lihat
> [`REQUIREMENTS_AND_DECISIONS.md`](REQUIREMENTS_AND_DECISIONS.md) D-008.

---

# 3. IMPLEMENTATION / IMPLEMENTASI

## 3.1 Implementasi UI dan Sistem

`[PLACEHOLDER]` — *"Sertakan screenshot fitur utama, penjelasan implementasi, struktur modul, dan cuplikan kode yang relevan."*

**Kosong.**

## 3.2 Implementasi Database

`[PLACEHOLDER]` — *"Sertakan physical schema/diagram, screenshot DBMS bila relevan, migration/script, dan penjelasan implementasi."*

**Kosong.**

## 3.3 Implementasi API / AI/ML

`[PLACEHOLDER]` — *"Untuk API, dokumentasikan endpoint yang benar-benar diimplementasikan. Untuk AI/ML, jelaskan pipeline data, training/testing, model, dan hasil."*

**Kosong.**

---

# 4. TESTING & EVALUATION / PENGUJIAN

## 4.1 Test Plan

Pada Test Plan ini difokuskan pada dua fungsi utama, yaitu chatbot RAG (FR-002) dan Referensi dasar
hukum (FR-003). Pengujian menggunakan metode **Black-box testing**, di mana penguji berfokus pada
fungsi dan output sistem dari sudut pandang pengguna tanpa melihat struktur internal. Teknik yang
digunakan antara lain:

1. Functional Testing
2. Boundary Value Testing
3. Equivalence Partitioning
4. Decision Table Testing

Pengujian dilakukan melalui lingkup **Client Environment** menggunakan Web Browser. Data uji meliputi
teks keluhan pengguna yang valid, keluhan yang tidak relevan dengan hukum, teks kosong, teks dengan
batas jumlah karakter tertentu, serta variasi keluhan yang sumber hukumnya tersedia maupun tidak
tersedia di basis data. Sebuah test case dinyatakan lolos apabila hasil aktual oleh sistem sesuai
dengan hasil yang diharapkan berdasarkan dokumen persyaratan.

## 4.2 Test Cases

| Test ID | Requirement | Fitur | Skenario | Input | Expected Result / Status |
|---|---|---|---|---|---|
| TC-001 | FR-002 | Chatbot RAG | Equivalence Partitioning: menguji partisi kelas input yang valid | Teks keluhan | Sistem memproses input menggunakan pengetahuan RAG dengan berhasil — `<...> / PASS` |
| TC-002 | FR-002 | Chatbot RAG | Equivalence Partitioning: menguji partisi kelas input yang tidak valid atau kosong | Teks keluhan (kosong) | Sistem menampilkan peringatan agar pengguna mengisi teks keluhan — `<...> / PASS` |
| TC-003 | FR-002 | Chatbot RAG | Equivalence Partitioning: menguji input yang tidak relevan dengan masalah ketenagakerjaan | Teks pertanyaan yang tidak berkaitan dengan ketenagakerjaan | Sistem menginformasikan bahwa pertanyaan berada di luar cakupan layanan dan tidak memberikan analisis hukum ketenagakerjaan — `<...> / PASS` |
| TC-004 | FR-002 | Chatbot RAG | Boundary Value Testing: menguji input dengan informasi yang belum mencukupi | Teks keluhan sangat singkat atau kurang jelas | Sistem meminta informasi tambahan melalui pertanyaan klarifikasi sebelum menghasilkan jawaban — `<...> / PASS` |
| TC-005 | FR-002 | Chatbot RAG | Boundary Value Testing: menguji batas maksimum input teks untuk menghindari kesalahan pada sistem | Teks keluhan (lebih dari batas maksimum karakter) | Input diterima sistem tanpa error dan berhasil diproses oleh mesin RAG — `<...> / PASS` |
| TC-006 | FR-002, FR-003 | Chatbot & Referensi | Decision Table Testing: kombinasi kondisi informasi lengkap dan sumber hukum yang memadai | Teks keluhan detail mengenai kasus yang aturan hukumnya ada di database RAG | Sistem menghasilkan jawaban yang relevan berdasarkan RAG dan menyertakan minimal satu referensi pasal/peraturan yang dapat ditelusuri — `<...> / PASS` |
| TC-007 | FR-002, FR-003 | Chatbot & Referensi | Decision Table Testing: kombinasi kondisi informasi lengkap dan sumber hukum yang tidak memadai | Teks keluhan detail mengenai kasus yang aturan hukumnya tidak ada di database RAG | Sistem menampilkan jawaban keterbatasan dan rujukan bantuan profesional (LBH) — `<...> / PASS` |
| TC-008 | FR-003 | Referensi Hukum | Functional Testing: memastikan jawaban chatbot menyertakan referensi hukum | Teks keluhan valid dengan sumber hukum tersedia | Jawaban chatbot menyertakan kutipan atau rujukan pasal/peraturan yang dapat ditelusuri pengguna — `<...> / PASS` |
| TC-009 | FR-002 | Chatbot RAG | Performance Testing: mengukur metrik kuantitatif waktu respons mesin LLM dan Vector DB | Teks keluhan yang valid | Sistem berhasil menampilkan jawaban RAG dan referensi hukum dalam waktu kurang dari 5 detik — `<...> / PASS` |

> ⚠️ **Catatan transkripsi:** kolom *Actual Result* seluruh test case masih berupa placeholder
> `<...> / PASS`. Status PASS belum didukung eksekusi. Lihat
> [`REQUIREMENTS_AND_DECISIONS.md`](REQUIREMENTS_AND_DECISIONS.md) D-006.

## 4.3 Test Results

`[PLACEHOLDER]` — *"Ringkas jumlah test case, pass/fail, dan area yang masih bermasalah."*

**Kosong.**

## 4.4 Defect dan Perbaikan

`[PLACEHOLDER]` — tabel template dengan satu baris contoh `BUG-001 / TC-001 / <deskripsi> / Low-Med-High / <tindakan> / Open-Fixed-Retest`.

**Kosong.**

## 4.5 User Evaluation

`[PLACEHOLDER]` — *"Jelaskan target responden, instrumen, prosedur, hasil, dan analisis user testing atau user satisfaction."*

**Kosong.**

---

# 5. REQUIREMENTS TRACEABILITY MATRIX

`[PLACEHOLDER]` — tabel template dengan satu baris contoh:

| Requirement | Use Case | Design | Implementation | Test Case | Test Result | Status |
|---|---|---|---|---|---|---|
| FR-001 | UC-001 | SEQ-001 / CLASS-001 | `<module/code>` | TC-001 | PASS/FAIL | `<status>` |

**Kosong.** Hanya satu baris contoh, bukan matriks lengkap.

---

# 6. LAMPIRAN

`[PLACEHOLDER]` — *"Sertakan artefak pendukung seperti detail wireframe, hasil wawancara, dataset, API specification lengkap, screenshot tambahan, log pengujian, atau dokumen relevan lainnya."*

**Kosong.**

---

## Ringkasan Kelengkapan Dokumen

| Bagian | Status |
|---|---|
| Lembar sampul | Terisi (metadata revisi tidak sinkron) |
| Pengantar (ringkasan, tujuan, referensi, singkatan) | `[PLACEHOLDER]` |
| 1.1 Business Context | Terisi |
| 1.2 Stakeholder | Terisi |
| 1.3 Scope dan Batasan | Terisi |
| 1.4 Kebutuhan Fungsional (11 FR) | Terisi |
| 1.5 Kebutuhan Non-Fungsional (3 NFR) | Terisi, minim |
| 1.6 Data Requirements | Terisi |
| 1.7 User Story (6 US) | Terisi (prioritas tidak konsisten dengan FR) |
| 1.8 Use Case (16 UC + activity) | Terisi |
| 2.1 Arsitektur Perangkat Lunak | `[PLACEHOLDER]` |
| 2.2 Rancangan UI/UX | `[PLACEHOLDER]` |
| 2.3 UML Design | Terisi (class, sequence, activity, deployment) |
| 2.4 Database Design / ERD | Terisi (cacat FK) |
| 2.5 API Design (13 endpoint) | Terisi |
| 2.6 Traceability Awal | Terisi sebagian |
| 3.1–3.3 Implementasi | `[PLACEHOLDER]` |
| 4.1 Test Plan | Terisi |
| 4.2 Test Cases (9 TC) | Terisi (hasil placeholder) |
| 4.3–4.5 Test Results, Defect, User Eval | `[PLACEHOLDER]` |
| 5. Requirements Traceability Matrix | `[PLACEHOLDER]` |
| 6. Lampiran | `[PLACEHOLDER]` |

---

*Transkripsi dibuat 2026-11-04 dari dokumen baseline RPL-Kelompok 2-2026 (PDF 35 halaman).*
