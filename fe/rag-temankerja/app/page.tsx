"use client";
import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowUp, BookOpen, MessageCircle } from "lucide-react";
import { DEFAULT_TOPIC_PROMPTS } from "@/lib/navigation";

export default function HomePage() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const launchChat = (promptText: string) => {
    const trimmed = promptText.trim();
    if (!trimmed) {
      router.push("/chat");
      return;
    }
    router.push(`/chat?q=${encodeURIComponent(trimmed)}`);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    launchChat(query);
  };

  return (
    <div className="flex flex-col flex-1 justify-between">
      <section className="text-center mt-4 md:mt-10 mb-10 md:mb-14">
        <h2 className="text-2xl md:text-4xl lg:text-5xl font-medium text-[#243d5c] leading-snug md:leading-tight">Halo pekerja, apa yang <br /> bisa saya bantu hari ini?</h2>
      </section>

      <section className="w-full max-w-3xl mx-auto space-y-6 mt-auto">
        <form onSubmit={handleSubmit} className="flex items-center gap-3 md:gap-4">
          <div className="flex-1 bg-[#e7edf2] rounded-full px-5 md:px-7 py-3.5 md:py-4 shadow-sm">
            <input type="text" placeholder="Mulai konsultasi ..." value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Tulis pertanyaan konsultasi ketenagakerjaan" className="w-full bg-transparent border-none outline-none text-[#243d5c] placeholder-slate-400 text-sm md:text-base"/>
          </div>
          <button type="submit" aria-label="Kirim ke ruang konsultasi" className="w-12 h-12 md:w-14 md:h-14 bg-[#e7edf2] rounded-full flex items-center justify-center text-[#5a7184] hover:bg-[#d6e0e8] transition-colors flex-shrink-0 shadow-sm cursor-pointer">
            <ArrowUp size={22} />
          </button>
        </form>

        <div>
          <p className="text-sm md:text-base text-[#243d5c] mb-3 ml-1 md:text-center">Atau tentukan keluhanmu</p>
          <div className="flex gap-2 md:justify-center overflow-x-auto">
            {DEFAULT_TOPIC_PROMPTS.map((topic) => (
              <button key={topic} type="button" onClick={() => launchChat(topic)} className="w-full bg-[#e3efee] text-[#1f7a71] text-xs md:text-sm font-medium px-4 md:px-6 py-3 rounded-xl md:rounded-2xl hover:bg-[#d1e6e4] transition-colors cursor-pointer">
                {topic}
              </button>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}