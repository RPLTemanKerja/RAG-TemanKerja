import React from "react";
import Link from "next/link";
import { Lock, MessageCircle, UserCheck } from "lucide-react";

export default function LoginPage() {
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

        <p className="text-xs md:text-sm text-slate-600 leading-relaxed">Pada mode anonim, riwayat chat tidak tersimpan permanen lintas perangkat ketika sesi berakhir atau browser dibersihkan, percakapan sebelumnya tidak dapat dipulihkan dari akun.</p>

        <Link href="/chat" className="inline-flex items-center justify-center gap-2 w-full rounded-2xl bg-[#1f7a71] px-5 py-3 text-sm font-medium text-white hover:bg-[#19635c] transition-colors">
          <MessageCircle size={18} />
          <span>Lanjut Konsultasi sebagai Tamu</span>
        </Link>
      </section>

      <section className="rounded-3xl border border-dashed border-[#cce3e1] bg-[#f7fbfa] p-6 space-y-3">
        <div className="flex items-center gap-2 text-[#1b365d]">
          <Lock size={18} className="text-[#f39c12]" />
          <h3 className="text-sm font-semibold">Masuk dengan Akun (Dalam Perencanaan)</h3>
        </div>
        <p className="text-xs md:text-sm text-slate-600 leading-relaxed">Fitur login opsional (OAuth/SSO) untuk menyimpan riwayat konsultasi dan draf aduan lintas perangkat sedang disiapkan di sisi backend. Setelah aktif, tombol masuk akan tersedia di sini.</p>
        <button type="button" disabled className="w-full rounded-2xl bg-slate-200 px-5 py-3 text-sm font-medium text-slate-500 cursor-not-allowed">
          Masuk dengan Akun (Belum Tersedia)
        </button>
      </section>
    </div>
  );
}