"use client";
import React, { useState } from "react";
import { useSearchParams } from "next/navigation";
import { ArrowUp, RotateCcw } from "lucide-react";
import { DEFAULT_TOPIC_PROMPTS } from "@/lib/navigation";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  isPreviewPlaceholder?: boolean;
}

const CHAT_TOPICS = [
  ...DEFAULT_TOPIC_PROMPTS,
  "Cuti Haid & Melahirkan",
  "BPJS Ketenagakerjaan",
];

function buildPreviewAssistantReply(suffix: string): ChatMessage {
  return {
    id: `preview-${suffix}`,
    role: "assistant",
    isPreviewPlaceholder: true,
    content: "Pratinjau UI Tahap 1: Alur navigasi dan ruang chat sudah aktif. Koneksi ke backend RAG (/api/v1/chat) beserta verifikasi sitasi pasal akan disambungkan pada Tahap 3.",
  };
}

function ChatWorkspaceInner({ initialQuery }: { initialQuery: string }) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    if (!initialQuery) return [];
    return [
      { id: "initial-user", role: "user", content: initialQuery },
      buildPreviewAssistantReply("initial"),
    ];
  });

  const sendMessage = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setMessages((prev) => {
      const turn = prev.length;
      const userMsg: ChatMessage = {
        id: `user-${turn}`,
        role: "user",
        content: trimmed,
      };
      return [...prev, userMsg, buildPreviewAssistantReply(String(turn))];
    });
    setInput("");
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  const handleReset = () => {
    setMessages([]);
    setInput("");
  };

  return (
    <div className="flex flex-col flex-1 w-full max-w-3xl mx-auto">
      <div className="flex items-center justify-between gap-2 mb-4">
        <span className="inline-flex items-center rounded-full bg-[#e3efee] px-3 py-1 text-xs font-medium text-[#1f7a71]">Pratinjau UI Tahap 1 · Mode Anonim</span>
        {messages.length > 0 && (
          <button type="button" onClick={handleReset} className="inline-flex items-center gap-1.5 text-xs font-medium text-[#1f7a71] hover:underline cursor-pointer">
            <RotateCcw size={14} />
            <span>Chat baru</span>
          </button>
        )}
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto pb-6">
        <div className="space-y-2 max-w-md">
          <div className="rounded-2xl rounded-tl-sm bg-[#ccf5eb] px-4 py-3 text-sm text-[#1b365d] shadow-xs">
            <p className="font-medium">Halo, Pekerja</p>
            <p>Apa yang bisa dibantu?</p>
          </div>
          <div className="rounded-2xl rounded-tl-sm bg-[#ccf5eb] px-4 py-2.5 text-sm text-[#1b365d] shadow-xs inline-block">Beri tahu keluhanmu</div>
        </div>

        {messages.length === 0 && (
          <div className="flex flex-wrap gap-2 pt-1 max-w-xl">
            {CHAT_TOPICS.map((topic) => (
              <button key={topic} type="button" onClick={() => sendMessage(topic)} className="rounded-xl bg-[#e3efee] border border-[#cce3e1] px-4 py-2 text-xs md:text-sm font-medium text-[#1f7a71] hover:bg-[#d1e6e4] transition-colors cursor-pointer">
                {topic}
              </button>
            ))}
          </div>
        )}

        {messages.map((msg) => {
          if (msg.role === "user") {
            return (
              <div key={msg.id} className="flex justify-end">
                <div className="max-w-[85%] md:max-w-[75%] rounded-2xl rounded-tr-sm bg-[#e7edf2] px-4 py-3 text-sm text-[#243d5c] shadow-xs">{msg.content}</div>
              </div>
            );
          }

          return (
            <div key={msg.id} className="space-y-2.5 max-w-[90%] md:max-w-[80%]">
              <div className="rounded-2xl rounded-tl-sm bg-[#ccf5eb] px-4 py-3 text-sm text-[#1b365d] shadow-xs space-y-2">
                <p className="leading-relaxed">{msg.content}</p>
                {msg.isPreviewPlaceholder && (
                  <p className="text-[11px] text-[#0f766e]">Sitasi pasal hanya ditampilkan setelah terverifikasi oleh backend.</p>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                <button type="button" disabled title="Akan aktif setelah terhubung ke API draft pada Tahap 2-3" className="rounded-lg bg-[#5a6978] px-4 py-2 text-xs font-medium text-white opacity-70 cursor-not-allowed">
                  Buat Aduan
                </button>
                <button type="button" disabled title="Akan dilengkapi pada Tahap 2" className="rounded-lg bg-[#5a6978] px-4 py-2 text-xs font-medium text-white opacity-70 cursor-not-allowed">
                  Berikan Feedback
                </button>
              </div>
            </div>
          );
        })}
      </div>

      <form onSubmit={handleSubmit} className="flex items-center gap-3 pt-3 mt-auto">
        <div className="flex-1 bg-[#e7edf2] rounded-full px-5 py-3.5 shadow-sm">
          <input type="text" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Tulis keluhan kamu..." aria-label="Tulis keluhan ketenagakerjaan" className="w-full bg-transparent border-none outline-none text-[#243d5c] placeholder-slate-400 text-sm md:text-base"/>
        </div>
        <button type="submit" aria-label="Kirim pesan" className="w-12 h-12 bg-[#e7edf2] rounded-full flex items-center justify-center text-[#5a7184] hover:bg-[#d6e0e8] transition-colors flex-shrink-0 shadow-sm cursor-pointer">
          <ArrowUp size={22} />
        </button>
      </form>
    </div>
  );
}

export function ChatWorkspace() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q")?.trim() ?? "";

  return <ChatWorkspaceInner key={initialQuery} initialQuery={initialQuery} />;
}