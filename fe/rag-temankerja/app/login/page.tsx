"use client";

import React, { useState } from "react";
import Link from "next/link";
import { KeyRound, Mail, UserCircle } from "lucide-react";

function GoogleIcon() {
  return (
    <svg viewBox="0 0 24 24" className="w-5 h-5" aria-hidden="true">
      <path fill="#EA4335" d="M12 5.04c1.64 0 3.12.56 4.28 1.66l3.2-3.2C17.53 1.69 14.96.6 12 .6 7.45.6 3.52 3.21 1.6 7.01l3.73 2.9C6.22 7.21 8.88 5.04 12 5.04z"/>
      <path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.55-.2-2.27H12v4.51h6.47c-.29 1.48-1.14 2.74-2.41 3.58l3.7 2.87c2.16-1.99 3.73-4.93 3.73-8.69z"/>
      <path fill="#FBBC05" d="M5.33 14.09A6.94 6.94 0 0 1 4.96 12c0-.73.13-1.43.37-2.09L1.6 7.01A11.39 11.39 0 0 0 .4 12c0 1.84.44 3.58 1.2 5.09l3.73-3z"/>
      <path fill="#34A853" d="M12 23.4c3.24 0 5.96-1.07 7.95-2.9l-3.7-2.87c-1.07.72-2.44 1.15-4.25 1.15-3.12 0-5.78-2.11-6.73-4.96l-3.73 2.9C3.52 20.79 7.45 23.4 12 23.4z"/>
    </svg>
  );
}

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(
      "Pratinjau UI: autentikasi akun di backend belum aktif. Gunakan 'Masuk sebagai tamu' untuk langsung berkonsultasi.",
    );
  };

  return (
    <div className="relative min-h-screen bg-[#FDFDFD] text-[#243d5c] overflow-hidden flex flex-col items-center justify-center px-12 py-10">
      <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
        <div className="absolute top-12 -right-48 w-72 h-72 md:w-[460px] md:h-[460px] bg-[#fde3ba] rounded-full mix-blend-multiply filter blur-2xl md:blur-[100px] opacity-80" />
        <div className="absolute -bottom-24 -left-20 w-[420px] h-[420px] md:w-[680px] md:h-[680px] bg-[#b9ded9] rounded-full mix-blend-multiply filter blur-2xl md:blur-[110px] opacity-85" />
      </div>

      <div className="relative z-10 w-full max-w-sm space-y-7">
        <div className="flex flex-col gap-12 pb-12">
          <h1 className="text-2xl md:text-3xl font-bold text-[#1b365d] text-center">Masuk ke Akun</h1>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="flex items-center gap-3 rounded-full border border-slate-300/70 bg-transparent px-5 py-3.5 shadow-2xs">
              <Mail size={18} className="text-slate-400 flex-shrink-0" />
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" aria-label="Email" className="w-full bg-transparent border-none outline-none text-sm text-[#243d5c] placeholder-slate-400"/>
            </div>

            <div className="flex items-center gap-3 rounded-full border border-slate-300/70 bg-transparent px-5 py-3.5 shadow-2xs">
              <KeyRound size={18} className="text-slate-400 flex-shrink-0" />
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Kata Sandi" aria-label="Kata Sandi" className="w-full bg-transparent border-none outline-none text-sm text-[#243d5c] placeholder-slate-400"/>
            </div>

            <button type="submit" className="w-full rounded-full bg-[#e6bb67] hover:bg-[#dca94b] py-3.5 text-sm font-semibold text-[#1b365d] transition-colors shadow-xs cursor-pointer mt-2">
              Masuk
            </button>
          </form>

          {notice && (
            <div className="rounded-2xl bg-white/85 border border-[#cce3e1] px-4 py-3 text-xs text-[#1b365d] text-center leading-relaxed">{notice}</div>
          )}
        </div>

        <div className="flex items-center gap-3 text-xs text-slate-500 py-4">
          <div className="h-px flex-1 bg-slate-300/70" />
          <span>atau</span>
          <div className="h-px flex-1 bg-slate-300/70" />
        </div>

        <div className="space-y-3">
          <button type="button" onClick={() => setNotice( "Pratinjau UI: login Google (OAuth/SSO) akan disambungkan setelah backend auth tersedia.",)} className="w-full flex items-center justify-center gap-2.5 rounded-full bg-[#e6bb67]/90 hover:bg-[#dca94b] py-3.5 text-sm font-semibold text-[#1b365d] transition-colors shadow-xs cursor-pointer">
            <GoogleIcon />
            <span>Masuk dengan Google</span>
          </button>

          <Link href="/chat" className="w-full flex items-center justify-center gap-2.5 rounded-full bg-[#e6bb67]/90 hover:bg-[#dca94b] py-3.5 text-sm font-semibold text-[#1b365d] transition-colors shadow-xs">
            <UserCircle size={20} className="text-[#1b365d]" />
            <span>Masuk sebagai tamu</span>
          </Link>
        </div>

        <p className="text-center text-xs text-[#1b365d]">
          Belum memiliki akun?{" "}
          <Link href="/daftar" className="underline hover:opacity-80">Buat akun</Link>
        </p>
      </div>
    </div>
  );
}