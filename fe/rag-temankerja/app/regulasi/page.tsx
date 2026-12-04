"use client";

import React, { useState } from "react";
import { Search } from "lucide-react";

type RegulationCategory =
  | "Semua"
  | "Undang-Undang"
  | "Peraturan Pemerintah"
  | "Peraturan Menteri";

interface RegulationPreviewItem {
  id: string;
  title: string;
  summary: string;
  category: Exclude<RegulationCategory, "Semua">;
}

const FILTER_CATEGORIES: RegulationCategory[] = [
  "Semua",
  "Undang-Undang",
  "Peraturan Pemerintah",
  "Peraturan Menteri",
];

const PREVIEW_REGULATIONS: RegulationPreviewItem[] = [
  { id: "reg-1", title: "[Nama Regulasi]", summary: "Ringkasan isi Regulasi", category: "Undang-Undang", },
  { id: "reg-2", title: "[Nama Regulasi]", summary: "Ringkasan isi Regulasi", category: "Peraturan Pemerintah", },
  { id: "reg-3", title: "[Nama Regulasi]", summary: "Ringkasan isi Regulasi", category: "Undang-Undang", },
  { id: "reg-4", title: "[Nama Regulasi]", summary: "Ringkasan isi Regulasi", category: "Peraturan Menteri", },
];

export default function RegulasiPage() {
  const [keyword, setKeyword] = useState("");
  const [activeCategory, setActiveCategory] = useState<RegulationCategory>("Semua");
  const [selectedNotice, setSelectedNotice] = useState<string | null>(null);

  const filteredItems = PREVIEW_REGULATIONS.filter((item) => {
    const matchCategory = activeCategory === "Semua" || item.category === activeCategory;
    const trimmed = keyword.trim().toLowerCase();
    const matchKeyword = !trimmed || item.title.toLowerCase().includes(trimmed) || item.summary.toLowerCase().includes(trimmed) || item.category.toLowerCase().includes(trimmed);
    return matchCategory && matchKeyword;
  });

  return (
    <div className="w-full max-w-2xl mx-auto flex flex-col items-center space-y-5">
      <h2 className="text-center text-2xl md:text-3xl font-bold text-white leading-snug tracking-tight pt-1">Pencarian Referensi<br />Dasar Hukum</h2>

      <div className="w-full flex items-center gap-3 bg-white rounded-full px-5 py-3.5 shadow-md">
        <Search size={20} className="text-slate-500 flex-shrink-0" />
        <input type="text" value={keyword} onChange={(e) => setKeyword(e.target.value)} placeholder="Cari undang-undang, pasal, topik..." aria-label="Cari undang-undang, pasal, atau topik" className="w-full bg-transparent border-none outline-none text-sm md:text-base text-[#243d5c] placeholder-slate-400"/>
      </div>

      <div role="tablist" aria-label="Filter jenis regulasi" className="w-full flex flex-wrap items-center justify-center gap-2">
        {FILTER_CATEGORIES.map((category) => {
          const active = activeCategory === category;
          return (
            <button key={category} type="button" role="tab" aria-selected={active} onClick={() => setActiveCategory(category)} className={`rounded-full px-4 py-1.5 text-[11px] md:text-xs font-medium transition-colors cursor-pointer ${ active ? "bg-[#b38b34] text-white font-semibold shadow-xs" : "bg-white/45 text-[#1b365d] hover:bg-white/65" }`}>
              {category}
            </button>
          );
        })}
      </div>

      {selectedNotice && (
        <div className="w-full rounded-2xl bg-white/85 px-4 py-2.5 text-xs text-[#1b365d] text-center shadow-xs">{selectedNotice}</div>
      )}

      <div className="w-full space-y-3.5 pt-1">
        {filteredItems.length === 0 ? (
          <div className="rounded-2xl bg-[#b7e1da]/90 px-5 py-6 text-center text-sm text-[#1b365d]">Tidak ada pratinjau regulasi yang cocok dengan filter saat ini.</div>
        ) : (
          filteredItems.map((item) => (
            <div key={item.id} className="rounded-2xl bg-[#b7e1da]/90 px-5 py-4 shadow-sm flex items-center justify-between gap-4">
              <div className="min-w-0 space-y-1">
                <h3 className="text-sm md:text-base font-bold text-[#1b365d] truncate">{item.title}</h3>
                <p className="text-xs md:text-sm text-[#243d5c]/80">{item.summary} · {item.category}</p>
              </div>

              <button
                type="button"
                // onClick={() =>
                //   setSelectedNotice(
                //     "Pratinjau UI: tautan sumber resmi JDIH/BPK akan dimuat dari backend (/api/v1/laws) pada Tahap 3.",
                //   )
                // }
                className="flex-shrink-0 w-28 rounded-lg bg-[#e5e7eb] px-3 py-2 text-[11px] font-medium text-[#243d5c] leading-tight text-center hover:bg-[#f39c12] hover:text-white transition-colors cursor-pointer"
              >
                Buka sumber resmi
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
