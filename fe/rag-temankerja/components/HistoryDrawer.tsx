"use client";
import React from "react";
import Link from "next/link";
import { MessageSquarePlus, ShieldAlert, X } from "lucide-react";

interface HistoryDrawerProps {
  open: boolean;
  onClose: () => void;
  onNewChat?: () => void;
}

export function HistoryDrawer({ open, onClose, onNewChat }: HistoryDrawerProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex" role="dialog" aria-modal="true" aria-label="Riwayat konsultasi">
      <div className="fixed inset-0 bg-[#1b365d]/30 backdrop-blur-[2px]" onClick={onClose}/>
      <aside className="relative z-10 w-72 max-w-[85vw] bg-[#FDFDFD] h-full shadow-2xl flex flex-col p-5 border-r border-[#e3efee]">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-bold text-[#1b365d]">Riwayat Sesi</h2>
          <button type="button" onClick={onClose} aria-label="Tutup drawer riwayat" className="w-9 h-9 rounded-full bg-[#e3efee] text-[#1f7a71] flex items-center justify-center hover:bg-[#d1e6e4] transition-colors">
            <X size={18} />
          </button>
        </div>

        <Link href="/chat" onClick={() => { onNewChat?.(); onClose(); }} className="flex items-center justify-center gap-2 w-full py-3 px-4 rounded-2xl bg-[#1f7a71] text-white text-sm font-medium hover:bg-[#19635c] transition-colors mb-6">
          <MessageSquarePlus size={18} />
          <span>Chat baru</span>
        </Link>

        <div className="flex-1 overflow-y-auto space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Sesi Perangkat Ini</p>
          <div className="rounded-2xl border border-[#e3efee] bg-[#f7fbfa] p-4 text-xs text-slate-600 leading-relaxed">
            Belum ada riwayat sesi tersimpan. Daftar sesi anonim perangkat ini
            akan muncul di sini setelah terhubung ke API pada Tahap 3.
          </div>
        </div>

        <div className="mt-4 pt-4 border-t border-[#e3efee] space-y-3">
          <div className="flex items-start gap-2.5 text-xs text-slate-600">
            <ShieldAlert size={16} className="text-[#f39c12] flex-shrink-0 mt-0.5" />
            <p>Mode anonim tidak menyinkronkan riwayat ke perangkat lain.</p>
          </div>
          <Link href="/login" onClick={onClose} className="block w-full text-center py-2.5 px-4 rounded-xl border border-[#1f7a71] text-[#1f7a71] text-xs font-semibold hover:bg-[#e3efee] transition-colors">
            Masuk untuk simpan riwayat
          </Link>
        </div>
      </aside>
    </div>
  );
}