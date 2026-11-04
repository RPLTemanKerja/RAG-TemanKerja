"use client";

import React, { useState } from "react";
import { User, ArrowUp, Settings, BookOpen, Home, MessageCircle, LogOut } from "lucide-react";

export default function TemanKerjaPage() {
  const [query, setQuery] = useState("");

  const handleSubmit = async () => {
    if (!query.trim()) return;
    console.log("Mengirim prompt ke model RAG:", query);
    // TODO: Masukkan logika pemanggilan API backend RAG
  };

  return (
    <div className="relative min-h-screen bg-[#FDFDFD] overflow-hidden flex flex-col font-sans w-full">
      <div className="absolute top-16 -left-48 md:-top-40 md:-left-40 w-80 h-80 md:w-[600px] md:h-[600px] bg-[#aed9d4] rounded-full mix-blend-multiply filter blur-xl md:blur-[100px] z-0"></div>
      <div className="absolute top-32 -left-4 md:top-40 md:-left-20 w-44 h-44 md:w-96 md:h-96 border-[0.5px] border-[#CCFBF1] rounded-full z-5"></div>
      <div className="absolute top-64 -left-4 md:top-64 md:-left-10 w-20 h-20 md:w-72 md:h-72 border-[0.5px] border-[#0F766E] rounded-full z-5"></div>
      <div className="absolute top-[40%] -right-20 md:-right-48 w-44 h-44 md:w-[700px] md:h-[700px] bg-[#fde3ba] rounded-full mix-blend-multiply filter blur-xl md:blur-[120px] z-0"></div>
      <div className="absolute top-[40%] -right-12 md:-right-20 w-40 h-40 md:w-[500px] md:h-[500px] border-[0.5px] border-[#f8c78c] rounded-full z-5"></div>
      <div className="absolute top-[28%] -right-20 md:-right  -40 w-32 h-32 md:w-[600px] md:h-[600px] border-[0.5px] border-[#f8c78c] rounded-full z-5"></div>

      <div className="relative z-10 flex flex-col flex-1 px-6 md:px-16 lg:px-32 pt-12 md:pt-16 pb-32 md:pb-40">
        <header className="flex justify-between items-center mb-16 md:mb-24">
          <h1 className="text-xl md:text-2xl font-bold text-[#1b365d]">Teman Kerja</h1>
          <div className="flex items-center gap-3 md:gap-4">
            <div className="text-right">
              <p className="text-[10px] md:text-xs text-gray-500">Selamat datang kembali</p>
              <p className="text-sm md:text-base font-semibold text-[#64748b]">Nande Nandeya</p>
            </div>
            <div className="w-10 h-10 md:w-12 md:h-12 rounded-full border border-[#1b756c] flex items-center justify-center text-[#1b756c] bg-white">
              <User size={20} className="md:w-6 md:h-6" />
            </div>
          </div>
        </header>

        <div className="text-center mb-16 md:mb-24 md:mt-10">
          <h2 className="text-2xl md:text-4xl lg:text-5xl font-medium text-[#243d5c] leading-snug md:leading-tight">Halo pekerja, apa yang <br/> bisa saya bantu hari ini?</h2>
        </div>

        <div className="mt-auto w-full max-w-3xl mx-auto">
          <div className="flex items-center gap-3 md:gap-5 mb-6">
            <div className="flex-1 bg-[#e7edf2] rounded-full px-5 md:px-8 py-4 md:py-5 shadow-sm">
              <input type="text" placeholder="Mulai konsultasi ..." value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
                className="w-full bg-transparent border-none outline-none text-[#243d5c] placeholder-gray-400 md:text-lg"
              />
            </div>
            <button onClick={handleSubmit}
              className="w-14 h-14 md:w-16 md:h-16 bg-[#e7edf2] rounded-full flex items-center justify-center text-[#5a7184] hover:bg-[#d6e0e8] transition-colors flex-shrink-0 shadow-sm"
            >
              <ArrowUp size={24} className="md:w-7 md:h-7" />
            </button>
          </div>

          <div>
            <p className="text-sm md:text-base text-[#243d5c] mb-3 ml-1 md:text-center">Atau tentukan keluhanmu</p>
            <div className="flex gap-2 md:gap-4 overflow-x-auto pb-2 scrollbar-hide md:justify-center">
              {['Topik Umum 1', 'Topik Umum 2', 'Topik Umum 3'].map((topic, idx) => (
                <button key={idx}
                  className="bg-[#e3efee] text-[#719994] text-xs md:text-sm font-medium px-6 md:px-8 py-3 md:py-4 rounded-xl md:rounded-2xl flex-shrink-0 hover:bg-[#d1e6e4] transition-colors"
                >
                  {topic}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="absolute md:fixed bottom-0 left-0 w-full h-[88px] md:h-[100px] bg-[#1f7a71] rounded-t-3xl md:rounded-t-[3rem] flex justify-center z-20 shadow-2xl">
        <div className="w-full max-w-2xl flex justify-between items-center px-6 md:px-0 h-full relative">
          <div className="flex gap-6 md:gap-10">
            <button className="w-12 h-12 md:w-14 md:h-14 bg-[#cce3e1] rounded-full flex items-center justify-center text-[#1f7a71] hover:bg-white transition-colors">
              <Settings size={24} />
            </button>
            <button className="w-12 h-12 md:w-14 md:h-14 bg-[#cce3e1] rounded-full flex items-center justify-center text-[#1f7a71] hover:bg-white transition-colors">
              <BookOpen size={24} />
            </button>
          </div>

          <div className="absolute left-1/2 -top-8 md:-top-10 transform -translate-x-1/2 flex flex-col items-center">
            <div className="bg-[#fdfdfd] p-2 md:p-3 rounded-full">
              <button className="w-16 h-16 md:w-20 md:h-20 bg-[#f39c12] rounded-full flex items-center justify-center text-white shadow-lg hover:scale-105 transition-transform">
                <Home size={32} className="md:w-9 md:h-9" />
              </button>
            </div>
            <span className="text-white text-[10px] md:text-xs font-medium mt-1">Beranda</span>
          </div>

          <div className="flex gap-6 md:gap-10">
            <button className="w-12 h-12 md:w-14 md:h-14 bg-[#cce3e1] rounded-full flex items-center justify-center text-[#1f7a71] hover:bg-white transition-colors">
              <MessageCircle size={24} />
            </button>
            <button className="w-12 h-12 md:w-14 md:h-14 bg-[#cce3e1] rounded-full flex items-center justify-center text-[#1f7a71] hover:bg-white transition-colors">
              <LogOut size={24} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}