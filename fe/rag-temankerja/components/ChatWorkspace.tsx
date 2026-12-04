"use client";

import React, { useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowUp,
  Check,
  Copy,
  ExternalLink,
  RotateCcw,
  ShieldCheck,
  WifiOff,
} from "lucide-react";
import { useChatHeader } from "@/components/ChatHeaderContext";
import {
  GUIDED_TOPICS,
  type AnswerKind,
  type ChatMessage,
  type CitationItem,
  type TopicNode,
} from "@/lib/chat-types";

interface StatusMeta {
  label: string;
  bubbleClass: string;
  badgeClass: string;
  icon: React.ReactNode;
}

function getAnswerStatusMeta(kind: AnswerKind = "preview"): StatusMeta {
  switch (kind) {
    case "grounded_answer":
      return {
        label: "Berdasarkan Regulasi",
        bubbleClass: "bg-[#ccf5eb] text-[#1b365d]",
        badgeClass: "bg-[#0f766e]/10 text-[#0f766e]",
        icon: <ShieldCheck size={13} />,
      };
    case "insufficient_evidence":
    case "out_of_scope":
      return {
        label: "Bukti Terbatas · Rujukan LBH",
        bubbleClass: "bg-[#fef3c7] border border-[#f8c78c] text-[#1b365d]",
        badgeClass: "bg-[#b45309]/10 text-[#b45309]",
        icon: <AlertTriangle size={13} />,
      };
    case "service_unavailable":
      return {
        label: "Layanan Sedang Sibuk",
        bubbleClass: "bg-slate-100 border border-slate-200 text-slate-700",
        badgeClass: "bg-slate-200 text-slate-700",
        icon: <WifiOff size={13} />,
      };
    case "clarification_needed":
      return {
        label: "Perlu Klarifikasi",
        bubbleClass: "bg-[#ccf5eb] text-[#1b365d]",
        badgeClass: "bg-[#1f7a71]/10 text-[#1f7a71]",
        icon: <ShieldCheck size={13} />,
      };
    case "preview":
    default:
      return {
        label: "",
        bubbleClass: "bg-[#ccf5eb] text-[#1b365d]",
        badgeClass: "",
        icon: "",
      };
  }
}

function formatShortTitle(text: string): string {
  const clean = text.trim();
  if (clean.length <= 32) return clean;
  return `${clean.slice(0, 30).trimEnd()}...`;
}

function buildPreviewReply(suffix: string): ChatMessage {
  return {
    id: `preview-${suffix}`,
    role: "assistant",
    answerKind: "preview",
    content: "Alur konsultasi dan komponen jawaban sudah siap. Koneksi ke backend RAG beserta sitasi pasal terverifikasi akan disambungkan.",
    citations: [],
  };
}

function CitationBadges({ citations }: { citations?: CitationItem[] }) {
  if (!citations || citations.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1.5 pt-1">
      {citations.map((c) => {
        const label = c.paragraph ? `${c.law_title}, ${c.article} ${c.paragraph}` : `${c.law_title}, ${c.article}`;

        if (c.official_url) {
          return (
            <a key={c.chunk_id} href={c.official_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 rounded-full bg-[#e2e8f0]/90 px-2.5 py-1 text-[11px] font-medium text-[#243d5c] hover:bg-white transition-colors">
              <span className="truncate max-w-[200px]">{label}</span>
              <ExternalLink size={11} className="flex-shrink-0" />
            </a>
          );
        }

        return (
          <span key={c.chunk_id} className="inline-flex items-center rounded-full bg-[#e2e8f0]/90 px-2.5 py-1 text-[11px] font-medium text-[#243d5c]">{label}</span>
        );
      })}
    </div>
  );
}

function TypingIndicatorBubble() {
  return (
    <div role="status" aria-live="polite" className="inline-flex items-center gap-2.5 rounded-2xl rounded-tl-sm bg-[#ccf5eb] px-4 py-3 text-xs text-[#0f766e] shadow-xs">
      <span className="inline-flex items-center gap-1" aria-hidden="true">
        <span className="w-1.5 h-1.5 rounded-full bg-[#1f7a71] animate-bounce motion-reduce:animate-none [animation-delay:0ms]" />
        <span className="w-1.5 h-1.5 rounded-full bg-[#1f7a71] animate-bounce motion-reduce:animate-none [animation-delay:150ms]" />
        <span className="w-1.5 h-1.5 rounded-full bg-[#1f7a71] animate-bounce motion-reduce:animate-none [animation-delay:300ms]" />
      </span>
      <span className="font-medium">Menelusuri dasar hukum...</span>
    </div>
  );
}

function ChatWorkspaceInner({ initialQuery }: { initialQuery: string }) {
  const { setChatTitle } = useChatHeader();
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [activeTopics, setActiveTopics] = useState<TopicNode[] | null>(initialQuery ? null : GUIDED_TOPICS,);
  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    if (!initialQuery) return [];
    return [
      { id: "initial-user", role: "user", content: initialQuery },
      buildPreviewReply("initial"),
    ];
  });

  const pendingTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (initialQuery) {
      setChatTitle(formatShortTitle(initialQuery));
    } else {
      setChatTitle("Chat baru");
    }
    return () => {
      if (pendingTimerRef.current) {
        clearTimeout(pendingTimerRef.current);
      }
    };
  }, [initialQuery, setChatTitle]);

  const triggerPreviewReply = (promptText: string) => {
    if (pendingTimerRef.current) {
      clearTimeout(pendingTimerRef.current);
    }

    if (messages.length === 0) {
      setChatTitle(formatShortTitle(promptText));
    }
    setMessages((prev) => [
      ...prev,
      { id: `user-${prev.length}`, role: "user", content: promptText },
    ]);
    setActiveTopics(null);
    setIsLoading(true);

    pendingTimerRef.current = setTimeout(() => {
      setMessages((prev) => [
        ...prev,
        buildPreviewReply(String(prev.length)),
      ]);
      setIsLoading(false);
      pendingTimerRef.current = null;
    }, 650);
  };

  const handleTopicSelect = (node: TopicNode) => {
    if (isLoading) return;
    if (node.children && node.children.length > 0) {
      if (messages.length === 0) {
        setChatTitle(formatShortTitle(node.label));
      }
      setMessages((prev) => [
        ...prev,
        { id: `topic-${prev.length}`, role: "user", content: node.label },
      ]);
      setActiveTopics(node.children);
      return;
    }

    triggerPreviewReply(node.prompt || node.label);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;
    setInput("");
    triggerPreviewReply(trimmed);
  };

  const handleReset = () => {
    if (pendingTimerRef.current) {
      clearTimeout(pendingTimerRef.current);
      pendingTimerRef.current = null;
    }
    setIsLoading(false);
    setMessages([]);
    setInput("");
    setActiveTopics(GUIDED_TOPICS);
    setChatTitle("Chat baru");
  };

  const handleCopy = async (msg: ChatMessage) => {
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard) {
        await navigator.clipboard.writeText(msg.content);
      }
      setCopiedId(msg.id);
      setTimeout(() => {
        setCopiedId((prev) => (prev === msg.id ? null : prev));
      }, 1800);
    } catch {
      setCopiedId(null);
    }
  };

  return (
    <div className="flex flex-col flex-1 w-full max-w-3xl mx-auto">
      <div className="flex items-center justify-end gap-2 mb-3 min-h-[24px]">
        {(messages.length > 0 || isLoading) && (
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

        {messages.map((msg) => {
          if (msg.role === "user") {
            return (
              <div key={msg.id} className="flex justify-end">
                <div className="max-w-[85%] md:max-w-[75%] rounded-2xl rounded-tr-sm bg-[#e7edf2] px-4 py-3 text-sm text-[#243d5c] shadow-xs">{msg.content}</div>
              </div>
            );
          }

          const statusMeta = getAnswerStatusMeta(msg.answerKind);
          const isCopied = copiedId === msg.id;

          return (
            <div key={msg.id} className="space-y-2.5 max-w-[92%] md:max-w-[82%]">
              <div className={`rounded-2xl rounded-tl-sm px-4 py-3 text-sm shadow-xs space-y-2 ${statusMeta.bubbleClass}`}>
                <div className="flex items-center justify-between gap-2">
                  <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${statusMeta.badgeClass}`}>
                    {statusMeta.icon}
                    <span>{statusMeta.label}</span>
                  </span>
                </div>

                <p className="leading-relaxed whitespace-pre-line">{msg.content}</p>

                <CitationBadges citations={msg.citations} />

                {msg.answerKind === "preview" && (
                  <p className="text-[11px] text-[#0f766e]">Sitasi pasal hanya ditampilkan setelah terverifikasi oleh backend.</p>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button type="button" onClick={() => handleCopy(msg)} className="inline-flex items-center gap-1.5 rounded-lg bg-[#e3efee] px-3 py-2 text-xs font-medium text-[#1f7a71] hover:bg-[#d1e6e4] transition-colors cursor-pointer">
                  {isCopied ? <Check size={14} /> : <Copy size={14} />}
                  <span>{isCopied ? "Tersalin" : "Salin"}</span>
                </button>
                <button type="button" disabled title="Akan diaktifkan pada Tahap 2 Poin 2" className="rounded-lg bg-[#5a6978] px-4 py-2 text-xs font-medium text-white opacity-70 cursor-not-allowed">
                  Buat Aduan
                </button>
                <button type="button" disabled title="Akan diaktifkan pada Tahap 2 Poin 3" className="rounded-lg bg-[#5a6978] px-4 py-2 text-xs font-medium text-white opacity-70 cursor-not-allowed">
                  Berikan Feedback
                </button>
              </div>
            </div>
          );
        })}

        {!isLoading && activeTopics && activeTopics.length > 0 && (
          <div className="flex flex-wrap gap-2 pt-1 max-w-xl">
            {activeTopics.map((node) => (
              <button key={node.id} type="button" onClick={() => handleTopicSelect(node)} className="rounded-xl bg-[#e3efee] border border-[#cce3e1] px-4 py-2 text-xs md:text-sm font-medium text-[#1f7a71] hover:bg-[#d1e6e4] transition-colors cursor-pointer">
                {node.label}
              </button>
            ))}
          </div>
        )}

        {isLoading && <TypingIndicatorBubble />}
      </div>

      <form onSubmit={handleSubmit} className="flex items-center gap-3 pt-3 mt-auto">
        <div className="flex-1 bg-[#e7edf2] rounded-full px-5 py-3.5 shadow-sm">
          <input type="text" value={input} onChange={(e) => setInput(e.target.value)} disabled={isLoading} placeholder="Tulis keluhan kamu..." aria-label="Tulis keluhan ketenagakerjaan" className="w-full bg-transparent border-none outline-none text-[#243d5c] placeholder-slate-400 text-sm md:text-base disabled:opacity-60" />
        </div>
        <button type="submit" disabled={isLoading || !input.trim()} aria-label="Kirim pesan" className="w-12 h-12 bg-[#e7edf2] rounded-full flex items-center justify-center text-[#5a7184] hover:bg-[#d6e0e8] transition-colors flex-shrink-0 shadow-sm cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed">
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