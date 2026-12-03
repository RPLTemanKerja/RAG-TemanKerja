import React from "react";
import Image from "next/image";
import Link from "next/link";
import { BookOpen, MessageCircleQuestion } from "lucide-react";

export default function WelcomePage() {
  return (
    <div className="relative min-h-screen bg-[#FDFDFD] text-[#243d5c] overflow-hidden flex flex-col items-center justify-center px-6 py-12 font-sans">
      <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
        <div className="absolute top-12 -left-32 md:-top-24 md:-left-28 w-72 h-72 md:w-[520px] md:h-[520px] bg-[#aed9d4] rounded-full mix-blend-multiply filter blur-2xl md:blur-[100px] opacity-85" />
        <div className="absolute top-28 -left-10 md:top-36 md:-left-16 w-44 h-44 md:w-80 md:h-80 border-[0.5px] border-[#0F766E]/40 rounded-full" />
        <div className="absolute top-52 -left-16 md:top-60 md:-left-20 w-36 h-36 md:w-72 md:h-72 border-[0.5px] border-[#0F766E]/35 rounded-full" />

        <div className="absolute top-[42%] -right-24 md:-right-40 w-64 h-64 md:w-[560px] md:h-[560px] bg-[#fde3ba] rounded-full mix-blend-multiply filter blur-2xl md:blur-[110px] opacity-85" />
        <div className="absolute top-[42%] -right-12 md:-right-20 w-44 h-44 md:w-[420px] md:h-[420px] border-[0.5px] border-[#f8c78c] rounded-full" />
        <div className="absolute top-[30%] -right-20 md:-right-32 w-36 h-36 md:w-[500px] md:h-[500px] border-[0.5px] border-[#f8c78c] rounded-full" />
      </div>

      <div className="relative z-10 w-full max-w-md flex flex-col items-center text-center space-y-8">
        <h1 className="text-2xl md:text-3xl font-medium text-[#1b365d] leading-snug">
          Kenali <span className="font-bold">Hak Kerja</span> dengan<br />Tanya <span className="font-bold">Teman Kerja</span>
        </h1>

        <div aria-label="Logo Teman Kerja" className="relative w-28 h-28 md:w-32 md:h-32 rounded-[2rem] bg-white shadow-xl overflow-hidden flex items-center justify-center p-2">
          <Image src="/logo.webp" alt="Logo Teman Kerja" fill priority sizes="(max-width: 768px) 112px, 128px" className="object-contain p-2"/>
        </div>

        <p className="text-sm md:text-base text-[#243d5c]/85 leading-relaxed max-w-xs md:max-w-sm">Jawaban sesuai undang-undang ketenagakerjaan, lengkap dengan sumbernya</p>

        <div className="w-full grid grid-cols-2 gap-3.5 md:gap-4 pt-2">
          <Link href="/regulasi" className="flex items-center gap-3 rounded-2xl bg-white/95 border border-slate-100 px-4 py-4 shadow-md hover:shadow-lg hover:border-[#1f7a71]/30 transition-all text-left">
            <BookOpen size={24} className="text-slate-500 flex-shrink-0" strokeWidth={1.75}/>
            <span className="text-xs md:text-sm font-medium text-slate-600 leading-snug">Cari Referensi Hukum</span>
          </Link>

          <Link href="/home" className="flex items-center gap-3 rounded-2xl bg-white/95 border border-slate-100 px-4 py-4 shadow-md hover:shadow-lg hover:border-[#1f7a71]/30 transition-all text-left">
            <MessageCircleQuestion size={24} className="text-slate-500 flex-shrink-0" strokeWidth={1.75}/>
            <span className="text-xs md:text-sm font-medium text-slate-600 leading-snug">Mulai Konsultasi</span>
          </Link>
        </div>

        <p className="text-xs md:text-sm text-[#1b365d] pt-2">
          Sudah memiliki akun?{" "}
          <Link href="/login" className="underline font-semibold hover:opacity-80">Masuk</Link>
        </p>
      </div>
    </div>
  );
}