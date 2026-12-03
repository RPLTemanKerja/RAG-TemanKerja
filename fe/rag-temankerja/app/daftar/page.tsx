"use client";

import React, { useState } from "react";
import Link from "next/link";

export default function DaftarPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName.trim() || !email.trim() || !password) {
      setNotice("Lengkapi seluruh kolom terlebih dahulu.");
      return;
    }
    if (password !== confirmPassword) {
      setNotice("Konfirmasi password tidak sama.");
      return;
    }
    setNotice(
      "Pratinjau UI: pendaftaran akun di backend belum aktif. Kamu tetap bisa berkonsultasi sebagai tamu lewat halaman Masuk.",
    );
  };

  return (
    <div className="relative min-h-screen bg-[#FDFDFD] text-[#243d5c] overflow-hidden flex flex-col items-center justify-center px-12 py-10">
      {/* Ambient soft background blobs matching mockup */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
        <div className="absolute top-1/4 -left-40 w-64 h-64 md:w-[440px] md:h-[440px] bg-[#fde3ba] rounded-full mix-blend-multiply filter blur-2xl md:blur-[100px] opacity-80" />
        <div className="absolute bottom-16 -right-72 w-[420px] h-[420px] md:w-[680px] md:h-[680px] bg-[#b9ded9] rounded-full mix-blend-multiply filter blur-2xl md:blur-[110px] opacity-85" />
      </div>

      <div className="relative z-10 w-full max-w-sm space-y-7">
        <h1 className="text-2xl md:text-3xl font-bold text-[#1b365d] text-center">Daftar Akun</h1>

        <form onSubmit={handleSubmit} className="space-y-4">
          <input type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Nama lengkap" aria-label="Nama lengkap" className="w-full rounded-full border border-[#E2E8F0] bg-transparent px-5 py-3.5 text-sm text-[#243d5c] placeholder-slate-400 outline-none shadow-2xs"/>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Alamat email" aria-label="Alamat email" className="w-full rounded-full border border-[#E2E8F0] bg-transparent px-5 py-3.5 text-sm text-[#243d5c] placeholder-slate-400 outline-none shadow-2xs"/>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" aria-label="Password" className="w-full rounded-full border border-[#E2E8F0] bg-transparent px-5 py-3.5 text-sm text-[#243d5c] placeholder-slate-400 outline-none shadow-2xs"/>
          <input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} placeholder="Masukkan ulang password" aria-label="Masukkan ulang password" className="w-full rounded-full border border-[#E2E8F0] bg-transparent px-5 py-3.5 text-sm text-[#243d5c] placeholder-slate-400 outline-none shadow-2xs"/>

          <button type="submit" className="w-full rounded-full bg-[#e6bb67] hover:bg-[#dca94b] py-3.5 text-sm font-semibold text-[#1b365d] transition-colors shadow-xs cursor-pointer mt-2">
            Buat Akun
          </button>
        </form>

        {notice && (
          <div className="rounded-2xl bg-white/85 border border-[#cce3e1] px-4 py-3 text-xs text-[#1b365d] text-center leading-relaxed">{notice}</div>
        )}

        <div className="flex items-center gap-3 text-xs text-slate-500">
          <div className="h-px flex-1 bg-[#E2E8F0]" />
          <span>atau</span>
          <div className="h-px flex-1 bg-[#E2E8F0]" />
        </div>

        <p className="text-center text-xs text-[#1b365d]">
          Sudah memiliki akun?{" "}
          <Link href="/login" className="underline hover:opacity-80">Masuk</Link>
        </p>
      </div>
    </div>
  );
}