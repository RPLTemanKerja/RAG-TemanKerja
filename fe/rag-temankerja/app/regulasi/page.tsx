"use client";
import React, { useState } from "react";
import Link from "next/link";
import { BookOpen, MessageCircle, Search } from "lucide-react";

export default function RegulasiPage() {
  const [keyword, setKeyword] = useState("");
  return (
    <div className="w-full max-w-3xl mx-auto space-y-6">
      <div className="space-y-2">
        <p className="text-sm text-slate-600 leading-relaxed">Telusuri daftar peraturan dan pasal ketenagakerjaan yang tersedia di korpus resmi backend.</p>
      </div>

      <div className="flex items-center gap-3 bg-[#e7edf2] rounded-full px-5 py-3 shadow-sm">
        <Search size={18} className="text-[#5a7184] flex-shrink-0" />
        <input type="text" value={keyword} onChange={(e) => setKeyword(e.target.value)} placeholder="Cari topik atau nomor pasal (mis. pesangon, PKWT, cuti)..." aria-label="Cari regulasi ketenagakerjaan" className="w-full bg-transparent border-none outline-none text-sm md:text-base text-[#243d5c] placeholder-slate-400"/>
      </div>

      <div className="rounded-3xl border border-[#e3efee] bg-white/85 p-6 space-y-4 shadow-xs">
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 rounded-full bg-[#e3efee] text-[#1f7a71] flex items-center justify-center flex-shrink-0">
            <BookOpen size={20} />
          </div>
          <div className="space-y-1">
            <h2 className="text-base font-semibold text-[#1b365d]">Korpus Regulasi Siap Disambungkan (Tahap 3)</h2>
            <p className="text-xs md:text-sm text-slate-600 leading-relaxed">
              Halaman ini akan memuat daftar peraturan dari{" "}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
                GET /api/v1/laws
              </code>{" "}dan hasil pencarian dari{" "}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
                GET /api/v1/laws/search
              </code>{" "}lengkap dengan tautan resmi JDIH/BPK serta status verifikasi.
            </p>
            {keyword.trim() && (
              <p className="text-xs text-[#1f7a71] font-medium pt-1">Kata kunci aktif: &ldquo;{keyword.trim()}&rdquo; (pencarian live aktif setelah integrasi API).</p>
            )}
          </div>
        </div>

        <div className="pt-2">
          <Link href={ keyword.trim() ? `/chat?q=${encodeURIComponent(keyword.trim())}` : "/chat" } className="inline-flex items-center gap-2 rounded-xl bg-[#1f7a71] px-4 py-2.5 text-xs md:text-sm font-medium text-white hover:bg-[#19635c] transition-colors">
            <MessageCircle size={16} />
            <span>Tanyakan lewat Chatbot</span>
          </Link>
        </div>
      </div>
    </div>
  );
}