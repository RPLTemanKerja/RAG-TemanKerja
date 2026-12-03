import React from "react";
import Link from "next/link";
import { LogIn, MessageCircle, UserCheck, UserPlus } from "lucide-react";

export default function AkunPage() {
  return (
    <div className="w-full max-w-xl mx-auto space-y-6">
      <section className="rounded-3xl border border-[#e3efee] bg-white/90 p-6 space-y-4 shadow-xs">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-full bg-[#e3efee] text-[#1f7a71] flex items-center justify-center flex-shrink-0">
            <UserCheck size={22} />
          </div>
          <div>
            <h2 className="text-base md:text-lg font-bold text-[#1b365d]">Mode Anonim Aktif</h2>
            <p className="text-xs text-slate-500">Kamu dapat langsung berkonsultasi tanpa perlu membuat akun.</p>
          </div>
        </div>

        <p className="text-xs md:text-sm text-slate-600 leading-relaxed">Pada mode anonim, riwayat chat tidak tersimpan permanen lintas perangkat—ketika sesi berakhir atau browser dibersihkan, percakapan sebelumnya tidak dapat dipulihkan dari akun.</p>

        <Link href="/chat" className="inline-flex items-center justify-center gap-2 w-full rounded-2xl bg-[#1f7a71] px-5 py-3 text-sm font-medium text-white hover:bg-[#19635c] transition-colors">
          <MessageCircle size={18} />
          <span>Lanjut Konsultasi sebagai Tamu</span>
        </Link>
      </section>

      <section className="rounded-3xl border border-[#e3efee] bg-white/90 p-6 space-y-4 shadow-xs">
        <div>
          <h3 className="text-sm md:text-base font-bold text-[#1b365d]">Kelola Akun</h3>
          <p className="text-xs md:text-sm text-slate-600 mt-1 leading-relaxed">Masuk atau buat akun untuk menyimpan riwayat konsultasi dan draf aduan saat fitur autentikasi backend sudah aktif.</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Link href="/login" className="inline-flex items-center justify-center gap-2 rounded-2xl bg-[#e6bb67] px-5 py-3 text-sm font-semibold text-[#1b365d] hover:bg-[#dca94b] transition-colors">
            <LogIn size={17} />
            <span>Masuk ke Akun</span>
          </Link>
          <Link href="/daftar" className="inline-flex items-center justify-center gap-2 rounded-2xl border border-[#1f7a71] px-5 py-3 text-sm font-semibold text-[#1f7a71] hover:bg-[#e3efee] transition-colors">
            <UserPlus size={17} />
            <span>Daftar Akun</span>
          </Link>
        </div>
      </section>
    </div>
  );
}