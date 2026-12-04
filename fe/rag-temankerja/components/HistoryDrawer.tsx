"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  Check,
  List,
  MoreVertical,
  Pin,
  Share2,
  SquarePen,
  Trash2,
  Pencil,
} from "lucide-react";

export interface ConversationItem {
  id: string;
  title: string;
  pinned?: boolean;
}

const INITIAL_CONVERSATIONS: ConversationItem[] = [
  { id: "conv-1", title: "PHK tanpa pesangon", pinned: false },
  { id: "conv-2", title: "Kontrak PKWT berulang", pinned: false },
  { id: "conv-3", title: "Lembur tidak dibayar", pinned: false },
];

interface HistoryDrawerProps {
  open: boolean;
  onClose: () => void;
  activeTitle?: string;
}

export function HistoryDrawer({
  open,
  onClose,
  activeTitle = "PHK tanpa pesangon",
}: HistoryDrawerProps) {
  const router = useRouter();
  const [conversations, setConversations] = useState<ConversationItem[]>(
    INITIAL_CONVERSATIONS,
  );
  const [selectedId, setSelectedId] = useState<string>("conv-1");
  const [menuOpenId, setMenuOpenId] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingValue, setEditingValue] = useState("");
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);

  const sortedConversations = [...conversations].sort((a, b) => {
    if (Boolean(a.pinned) === Boolean(b.pinned)) return 0;
    return a.pinned ? -1 : 1;
  });

  const showToast = (msg: string) => {
    setFeedbackMsg(msg);
    setTimeout(() => setFeedbackMsg(null), 2000);
  };

  const handleNewChat = () => {
    setMenuOpenId(null);
    setSelectedId("");
    onClose();
    router.push("/chat");
  };

  const handleSelectConversation = (item: ConversationItem) => {
    if (editingId === item.id) return;
    setSelectedId(item.id);
    setMenuOpenId(null);
    onClose();
    router.push(`/chat?q=${encodeURIComponent(item.title)}`);
  };

  const handleTogglePin = (id: string) => {
    setConversations((prev) =>
      prev.map((c) => (c.id === id ? { ...c, pinned: !c.pinned } : c)),
    );
    setMenuOpenId(null);
  };

  const handleDelete = (id: string) => {
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (selectedId === id) setSelectedId("");
    setMenuOpenId(null);
  };

  const handleStartRename = (item: ConversationItem) => {
    setEditingId(item.id);
    setEditingValue(item.title);
    setMenuOpenId(null);
  };

  const handleSaveRename = (id: string) => {
    const trimmed = editingValue.trim();
    if (trimmed) {
      setConversations((prev) =>
        prev.map((c) => (c.id === id ? { ...c, title: trimmed } : c)),
      );
    }
    setEditingId(null);
  };

  const handleShare = async (item: ConversationItem) => {
    setMenuOpenId(null);
    const shareUrl = typeof window !== "undefined" ? `${window.location.origin}/chat?q=${encodeURIComponent(item.title)}` : item.title;
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard) {
        await navigator.clipboard.writeText(shareUrl);
      }
      showToast("Tautan percakapan disalin");
    } catch {
      showToast("Siap dibagikan");
    }
  };

  return (
    <div className={`fixed inset-0 z-50 flex transition-[visibility] duration-300 motion-reduce:transition-none ${ open ? "visible pointer-events-auto" : "invisible pointer-events-none" }`} role="dialog" aria-modal="true" aria-hidden={!open} aria-label="Semua Percakapan">
      <div className={`fixed inset-0 bg-[#0d3b36]/25 backdrop-blur-[1px] transition-opacity duration-300 ease-out motion-reduce:transition-none ${ open ? "opacity-100" : "opacity-0" }`} onClick={() => { setMenuOpenId(null); onClose(); }}/>

      <aside className={`relative z-10 w-[260px] sm:w-[280px] md:w-[300px] max-w-[85vw] bg-[#116e64] text-white h-full shadow-2xl flex flex-col px-5 md:px-10 pt-6 md:pt-10 pb-6 transition-transform duration-300 ease-out motion-reduce:transition-none ${ open ? "translate-x-0" : "-translate-x-full" }`}>
        <div className="flex items-center gap-3 mb-8 md:mb-10">
          <button type="button" onClick={onClose} aria-label="Tutup daftar percakapan" className="w-10 h-10 rounded-xl flex items-center justify-center text-white hover:bg-white/10 transition-colors cursor-pointer flex-shrink-0">
            <List size={22} />
          </button>
          <h2 className="text-base font-semibold tracking-tight whitespace-nowrap">Semua Percakapan</h2>
        </div>

        <button type="button" onClick={handleNewChat} className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-white hover:bg-white/15 transition-colors mb-5 cursor-pointer text-left">
          <SquarePen size={20} className="flex-shrink-0" />
          <span>Percakapan Baru</span>
        </button>

        {feedbackMsg && (
          <div className="mx-2 mb-3 rounded-xl bg-white/15 px-3 py-1.5 text-xs text-white/95">{feedbackMsg}</div>
        )}

        <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
          {sortedConversations.length === 0 ? (
            <p className="px-3 py-4 text-xs text-white/75 leading-relaxed">Belum ada percakapan. Klik &ldquo;Percakapan Baru&rdquo; untuk memulai konsultasi.</p>
          ) : (
            sortedConversations.map((item) => {
              const isSelected = selectedId === item.id || (!selectedId && item.title === activeTitle);
              const isMenuOpen = menuOpenId === item.id;
              const isEditing = editingId === item.id;

              return (
                <div key={item.id} className="relative">
                  <div className={`flex items-center justify-between gap-2 rounded-full pl-4 pr-2 py-2 transition-colors ${ isSelected ? "bg-white/25 text-white font-semibold" : "text-white/85 hover:bg-white/10" }`}>
                    {isEditing ? (
                      <form onSubmit={(e) => { e.preventDefault(); handleSaveRename(item.id); }} className="flex-1 flex items-center gap-1.5 min-w-0">
                        <input type="text" value={editingValue} onChange={(e) => setEditingValue(e.target.value)} onBlur={() => handleSaveRename(item.id)} autoFocus aria-label="Ganti nama percakapan" className="w-full bg-white/20 rounded-lg px-2 py-0.5 text-xs text-white placeholder-white/60 outline-none"/>
                        <button type="submit" aria-label="Simpan nama" className="p-1 rounded-full hover:bg-white/20 cursor-pointer">
                          <Check size={14} />
                        </button>
                      </form>
                    ) : (
                      <button type="button" onClick={() => handleSelectConversation(item)} className="flex-1 flex items-center gap-2 text-left text-xs sm:text-sm truncate cursor-pointer">
                        {item.pinned && (
                          <Pin size={13} className="flex-shrink-0 text-[#fde3ba]"/>
                        )}
                        <span className="truncate">{item.title}</span>
                      </button>
                    )}

                    {!isEditing && (
                      <button type="button" onClick={(e) => { e.stopPropagation(); setMenuOpenId(isMenuOpen ? null : item.id); }} aria-label={`Opsi untuk ${item.title}`} aria-expanded={isMenuOpen} className="p-1 rounded-full text-white/85 hover:text-white hover:bg-white/15 transition-colors cursor-pointer flex-shrink-0">
                        <MoreVertical size={16} />
                      </button>
                    )}
                  </div>

                  {isMenuOpen && (
                    <div role="menu" className="absolute right-1 top-10 z-30 w-44 rounded-xl bg-[#27897f] border border-white/15 shadow-xl py-1.5 text-xs text-white">
                      <button type="button" role="menuitem" onClick={() => handleShare(item)} className="w-full flex items-center gap-2.5 px-3.5 py-2 text-left hover:bg-white/15 transition-colors cursor-pointer">
                        <Share2 size={14} />
                        <span>Bagikan percakapan</span>
                      </button>
                      <button type="button" role="menuitem" onClick={() => handleTogglePin(item.id)} className="w-full flex items-center gap-2.5 px-3.5 py-2 text-left hover:bg-white/15 transition-colors cursor-pointer">
                        <Pin size={14} />
                        <span>{item.pinned ? "Lepas sematan" : "Sematkan"}</span>
                      </button>
                      <button type="button" role="menuitem" onClick={() => handleDelete(item.id)} className="w-full flex items-center gap-2.5 px-3.5 py-2 text-left hover:bg-white/15 transition-colors cursor-pointer">
                        <Trash2 size={14} />
                        <span>Hapus percakapan</span>
                      </button>
                      <button type="button" role="menuitem" onClick={() => handleStartRename(item)} className="w-full flex items-center gap-2.5 px-3.5 py-2 text-left hover:bg-white/15 transition-colors cursor-pointer">
                        <Pencil size={14} />
                        <span>Ganti nama</span>
                      </button>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>

        <div className="mt-4 pt-3 border-t border-white/15 text-[11px] text-white/75 flex items-center justify-between gap-2 px-1">
          <span>Pratinjau riwayat</span>
          <Link href="/login" onClick={onClose} className="underline text-white hover:text-[#fde3ba]">
            Masuk
          </Link>
        </div>
      </aside>
    </div>
  );
}