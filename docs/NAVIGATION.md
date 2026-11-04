# Struktur Navigasi — Teman Kerja

Dokumen ini memetakan struktur navigasi aplikasi berdasarkan `app/static/index.html`, `app/server.py`, `docs/REQUIREMENTS_AND_DECISIONS.md` (FR-001–FR-011), `docs/IMPLEMENTATION_PLAN.md` (P4–P6), dan `HANDOFF.md`. Diagram memakai Mermaid, bukan XML, karena dirender langsung oleh GitHub, VS Code, dan Obsidian, mudah di-diff, dan cukup diubah sebagai teks. Diagram adalah **usulan target**; hanya node berlabel `[sekarang]` yang terbukti ada di kode.

**Legenda status:**

| Label | Arti |
|---|---|
| `[sekarang]` | Diimplementasikan dan dapat dipakai pengguna |
| `[sebagian]` | Sebagian bentuk sudah ada atau terlihat, tetapi belum menjadi halaman/fitur penuh (termasuk kode backend tanpa UI) |
| `[rencana]` | Baru direncanakan, belum ada kode |

Kualifikasi setelah tanda titik dua, misalnya `[sebagian: banner]`, hanya menjelaskan bentuk yang sudah ada.

## 1. Sitemap campuran

```mermaid
flowchart TB
    R["Teman Kerja<br/>(/)"]

    subgraph PUB["Area publik / anonim"]
        KON["Konsultasi Kasus<br/>[sekarang]"]
        KAT["Katalog Regulasi<br/>[sekarang]"]
        BAN["Bantuan dan Disclaimer<br/>[sebagian: banner]"]
    end

    AUTH["Masuk / Keluar<br/>[rencana]"]

    subgraph AKUN["Area akun (opsional, perlu login)"]
        RWT["Riwayat Konsultasi<br/>[sebagian: resume sesi aktif<br/>di perangkat ini]"]
        DOK["Dokumen Saya<br/>[rencana]"]
        DRAF["Draf Aduan<br/>[sebagian]"]
        LBH["Ringkasan LBH<br/>[sebagian]"]
        FB["Umpan Balik<br/>[rencana]"]
        SET["Pengaturan<br/>[rencana]"]
    end

    subgraph ADM["Area admin (role terpisah)"]
        DASH["Dashboard Korpus<br/>[rencana]"]
        UPL["Upload dan Kurasi<br/>[rencana]"]
        REV["Review dan Publish<br/>[rencana]"]
        REG["Manajemen Regulasi<br/>[rencana]"]
        FBA["Umpan Balik Pengguna<br/>[rencana]"]
    end

    R --> KON
    R --> KAT
    R --> BAN
    KON -.->|"opsional: simpan riwayat"| AUTH
    KON -.->|"sesi aktif di perangkat ini"| RWT
    KAT -.->|"opsional"| AUTH
    AUTH -.->|"riwayat lintas perangkat"| RWT
    AUTH -.->|"gerbang akun"| DOK
    AUTH -.->|"gerbang akun"| FB
    AUTH -.->|"gerbang akun"| SET
    AUTH -.->|"gerbang role admin"| DASH
    DOK --> DRAF
    DOK --> LBH
    DASH --> UPL
    DASH --> REV
    DASH --> REG
    DASH --> FBA

    classDef sekarang fill:#ecfdf5,stroke:#047857,color:#064e3b
    classDef sebagian fill:#fffbeb,stroke:#b45309,color:#78350f
    classDef rencana fill:#f8fafc,stroke:#64748b,color:#334155,stroke-dasharray:5 5

    class KON,KAT sekarang
    class BAN,RWT,DRAF,LBH sebagian
    class AUTH,DOK,FB,SET,DASH,UPL,REV,REG,FBA rencana
```

> **Catatan:** aplikasi saat ini anonim dan hanya punya satu halaman `/` dengan dua tab. Belum ada `/login`, `/riwayat`, `/dokumen`, maupun `/admin`; node akun dan admin adalah desain target, bukan halaman yang sudah berjalan. Resume sesi aktif di perangkat yang sama sudah berjalan, sedangkan daftar riwayat multi-sesi lintas perangkat masih direncanakan.

## 2. Alur linear konsultasi

```mermaid
flowchart LR
    START["Mulai sesi<br/>[sekarang]"]
    INPUT["Tulis atau pilih<br/>contoh pertanyaan<br/>[sekarang]"]
    SEND["Kirim<br/>[sekarang]"]
    ANS["Jawaban + sitasi<br/>[sekarang]"]
    RELOAD["Muat ulang halaman<br/>[sekarang]"]
    FALL["Fallback jujur +<br/>rujukan LBH<br/>[sekarang]"]
    CLAR["Butuh klarifikasi<br/>[sekarang]"]
    FOLLOW["Tanya lanjut<br/>[sekarang]"]
    SRC["Buka sumber resmi<br/>(JDIH/BPK)<br/>[sekarang]"]
    COPY["Salin jawaban<br/>[sekarang]"]
    NEW["Mulai sesi baru<br/>[sekarang]"]

    subgraph NEXT["Langkah lanjutan (opsional)"]
        DRAF["Draf Aduan<br/>[sebagian]"]
        LBH["Ringkasan LBH<br/>[sebagian]"]
        FEED["Umpan Balik<br/>[rencana]"]
    end

    START --> INPUT
    INPUT --> SEND
    SEND --> ANS
    RELOAD -.->|"pulihkan transkrip"| ANS
    ANS -.->|"bukti tidak cukup"| FALL
    ANS -->|"butuh klarifikasi"| CLAR
    CLAR -->|"kembali ke input"| INPUT
    ANS -->|"tanya lanjut"| FOLLOW
    FOLLOW -->|"kembali ke input"| INPUT
    ANS -.->|"buka"| SRC
    ANS -->|"salin"| COPY
    ANS -->|"lanjut"| DRAF
    ANS -->|"lanjut"| LBH
    ANS -->|"lanjut"| FEED
    ANS -->|"sesi baru"| NEW
    NEW -->|"mulai lagi"| INPUT

    classDef sekarang fill:#ecfdf5,stroke:#047857,color:#064e3b
    classDef sebagian fill:#fffbeb,stroke:#b45309,color:#78350f
    classDef rencana fill:#f8fafc,stroke:#64748b,color:#334155,stroke-dasharray:5 5

    class START,INPUT,SEND,ANS,RELOAD,FALL,CLAR,FOLLOW,SRC,COPY,NEW sekarang
    class DRAF,LBH sebagian
    class FEED rencana
```

Alur ini hanya memetakan langkah yang terlihat pengguna; retrieval, validasi sitasi, dan panggilan model tidak dimasukkan. Klarifikasi saat ini berupa kalimat tambahan di jawaban, bukan halaman atau `answer_kind` terpisah.

## 3. Peta utility

```mermaid
flowchart LR
    subgraph AREA["Area aplikasi"]
        HOME["Teman Kerja<br/>(/)"]
        KON["Konsultasi Kasus"]
        KAT["Katalog Regulasi"]
        JAW["Jawaban + sitasi"]
    end

    U1["Pencarian regulasi<br/>[sekarang]<br/>(di Katalog)"]
    U2["Salin jawaban<br/>[sekarang]"]
    U3["Buka sumber resmi<br/>[sekarang]"]
    U4["Mulai sesi baru<br/>[sekarang]"]
    U5["Bantuan dan Disclaimer<br/>[sebagian]"]
    U6["Masuk / Keluar<br/>[rencana]"]
    U7["Pengaturan<br/>[rencana]"]

    KAT --> U1
    JAW --> U2
    JAW --> U3
    KAT --> U3
    KON --> U4
    HOME --> U5
    HOME --> U6
    HOME --> U7

    classDef sekarang fill:#ecfdf5,stroke:#047857,color:#064e3b
    classDef sebagian fill:#fffbeb,stroke:#b45309,color:#78350f
    classDef rencana fill:#f8fafc,stroke:#64748b,color:#334155,stroke-dasharray:5 5

    class U1,U2,U3,U4 sekarang
    class U5 sebagian
    class U6,U7 rencana
```

## Catatan implementasi

- Saat ini hanya ada satu halaman `/` dengan dua tab (Konsultasi Kasus, Katalog Regulasi) dan API utama `/api/v1/health`, `/api/v1/chat`, `/api/v1/laws/search`, `/api/v1/laws`, `/api/v1/sessions/{sid}`.
- Belum ada routing URL, login, riwayat lintas perangkat, halaman admin, atau unggah korpus.
- Draf Aduan dan Ringkasan LBH sudah ada sebagai fungsi backend dengan consent eksplisit, tetapi belum punya UI (karena itu `[sebagian]`).
- Peta ini adalah usulan target yang diturunkan dari FR-001–FR-011 dan P4–P6, bukan bukti bahwa semua halaman sudah dibuat.
