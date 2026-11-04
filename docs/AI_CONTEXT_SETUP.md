# Paket Konteks AI Coding Agent — Proyek RPL Legal RAG

> **Catatan status (2026-11-04):** paket konteks ini **sudah dipasang** di repository.
> Dokumen perencanaan berada di `docs/`, panduan ini disimpan sebagai rujukan asal-usul.
> Struktur aktual saat ini:
>
> ```text
> <project-root>/
> ├── README.md
> ├── AGENTS.md
> ├── HANDOFF.md
> └── docs/
>     ├── AI_CONTEXT_SETUP.md        (dokumen ini)
>     ├── IMPLEMENTATION_PLAN.md
>     ├── RAG_ARCHITECTURE.md
>     ├── REQUIREMENTS_AND_DECISIONS.md
>     ├── ROADMAP.md
>     ├── NAVIGATION.md
>     └── references/
>         └── doktek-rpl-1.pdf       (dokumen baseline RPL)
> ```
>
> Instruksi pemasangan di bawah dipertahankan sebagai catatan historis.

Salin berkas-berkas ini **ke root repository project** (pertahankan subfolder `docs/`). Gunakan `unzip -n` agar file dengan nama sama yang sudah ada tidak ditimpa:

```text
<project-root>/
├── CONTEXT_SETUP.md
├── AGENTS.md
├── handoff.md
└── docs/
    ├── IMPLEMENTATION_PLAN.md
    ├── RAG_ARCHITECTURE.md
    └── REQUIREMENTS_AND_DECISIONS.md
```

> `CONTEXT_SETUP.md` ini hanya panduan memasang paket konteks, bukan pengganti README proyek. Jangan overwrite README asli.
> Jika repo sudah punya `AGENTS.md` atau `handoff.md`, gabungkan isinya setelah membandingkan perubahan, jangan overwrite otomatis.

## Fungsi dokumen

- `AGENTS.md`: aturan agent saat membaca/mengubah repo; format huruf besar adalah konvensi yang lazim dideteksi coding agent.
- `handoff.md`: ringkasan informasi proyek dan pembahasan terdahulu; hal yang sudah menjadi keputusan vs yang masih usulan.
- `docs/IMPLEMENTATION_PLAN.md`: roadmap MVP, deliverables, quality gates, testing.
- `docs/RAG_ARCHITECTURE.md`: pipeline ingestion/query, data model, source validation, sitasi, privasi.
- `docs/REQUIREMENTS_AND_DECISIONS.md`: traceability dan hal yang belum konsisten di dokumen RPL.

Dokumen sumber `Proyek RPL (1).md` **tidak termasuk paket ini** karena sudah dimiliki tim; letakkan di repo jika memang ingin coding agent bisa membacanya, lalu sesuaikan path di `handoff.md`.

## Prompt untuk agent pada sesi baru

> Baca `AGENTS.md` dan `handoff.md`, lalu `docs/IMPLEMENTATION_PLAN.md`, `docs/RAG_ARCHITECTURE.md`, dan `docs/REQUIREMENTS_AND_DECISIONS.md`. Setelah itu audit repository dalam mode read-only. Laporkan (1) fitur yang benar-benar sudah diimplementasikan, (2) perbedaan source code dengan rancangan, (3) keputusan yang harus disepakati tim, dan (4) langkah paling kecil untuk membuat vertical slice ingestion → retrieval → jawaban bersitasi. Jangan menganggap file rencana sebagai bukti implementasi. Jangan ubah file dulu sampai aku memberi tugas coding spesifik.

Saat perubahan nyata dilakukan, update handoff dan status plan secara singkat berbasis bukti (commit, file, test).
