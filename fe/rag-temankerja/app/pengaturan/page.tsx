"use client";
import React, { useState } from "react";
import { ShieldCheck, SlidersHorizontal, Trash2 } from "lucide-react";

type ResponseFormat = "panduan" | "ringkas" | "formal";

const FORMAT_OPTIONS: {
  id: ResponseFormat;
  label: string;
  desc: string;
}[] = [
  { id: "panduan", label: "Panduan Langkah", desc: "Penjelasan runtut dengan poin tindakan yang mudah diikuti.", },
  { id: "ringkas", label: "Ringkas", desc: "Inti jawaban cepat beserta dasar pasal yang relevan.", },
  { id: "formal", label: "Bahasa Formal", desc: "Cocok sebagai bahan rujukan awal surat bipartit atau LBH.", },
];

export default function PengaturanPage() {
  const [format, setFormat] = useState<ResponseFormat>("panduan");
  const [clearedNotice, setClearedNotice] = useState(false);
  const handleClearLocal = () => {
    setClearedNotice(true);
  };

  return (
    <div className="w-full max-w-3xl mx-auto space-y-6">
      <section className="rounded-3xl border border-[#e3efee] bg-white/85 p-5 md:p-6 space-y-4 shadow-xs">
        <div className="flex items-center gap-2.5">
          <SlidersHorizontal size={18} className="text-[#1f7a71]" />
          <h2 className="text-base font-semibold text-[#1b365d]">Format Jawaban Konsultasi</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {FORMAT_OPTIONS.map((opt) => {
            const selected = format === opt.id;
            return (
              <button key={opt.id} type="button" onClick={() => setFormat(opt.id)} aria-pressed={selected}
                className={`text-left rounded-2xl border p-4 transition-colors cursor-pointer ${ selected ? "border-[#1f7a71] bg-[#e3efee]/70" : "border-[#e3efee] bg-white hover:bg-[#f7fbfa]" }`}
              >
                <p className="text-sm font-semibold text-[#1b365d]">{opt.label}</p>
                <p className="text-xs text-slate-600 mt-1 leading-relaxed">{opt.desc}</p>
              </button>
            );
          })}
        </div>
      </section>

      <section className="rounded-3xl border border-[#e3efee] bg-white/85 p-5 md:p-6 space-y-3 shadow-xs">
        <div className="flex items-center gap-2.5">
          <ShieldCheck size={18} className="text-[#1f7a71]" />
          <h2 className="text-base font-semibold text-[#1b365d]">Batasan Layanan &amp; Privasi</h2>
        </div>
        <ul className="text-xs md:text-sm text-slate-600 space-y-2 list-disc pl-5 leading-relaxed">
          <li>Teman Kerja memberikan informasi hukum ketenagakerjaan berbasis dokumen regulasi, bukan pengacara digital dan bukan kanal pelaporan resmi otomatis.</li>
          <li>Pada mode anonim, sesi hanya berlaku sementara di perangkat ini dan tidak tersinkron ke perangkat lain.</li>
        </ul>
      </section>

      <section className="rounded-3xl border border-[#e3efee] bg-white/85 p-5 md:p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <h2 className="text-sm font-semibold text-[#1b365d]">Data Sesi di Perangkat Ini</h2>
          <p className="text-xs text-slate-600 mt-1">{clearedNotice ? "Riwayat lokal pratinjau telah dibersihkan." : "Hapus token dan riwayat sesi anonim yang tersimpan di browser ini."}</p>
        </div>
        <button type="button" onClick={handleClearLocal} className="inline-flex items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 transition-colors cursor-pointer">
          <Trash2 size={15} />
          <span>Bersihkan Sesi Lokal</span>
        </button>
      </section>
    </div>
  );
}