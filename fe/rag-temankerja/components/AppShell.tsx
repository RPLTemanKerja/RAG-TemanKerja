"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { List, User } from "lucide-react";
import { BottomNav } from "@/components/BottomNav";
import { ChatHeaderProvider, useChatHeader } from "@/components/ChatHeaderContext";
import { HistoryDrawer } from "@/components/HistoryDrawer";

const ROUTE_TITLES: Record<string, string> = {
  "/chat": "Chat baru",
  "/regulasi": "Katalog Regulasi",
  "/pengaturan": "Pengaturan",
  "/akun": "Akun & Sesi",
};

function AppShellContent({ children }: { children: React.ReactNode }) {
  const pathname = usePathname() || "/";
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { chatTitle } = useChatHeader();
  const isStandaloneScreen = pathname === "/" || pathname === "/login" || pathname === "/daftar";
  if (isStandaloneScreen) {
    return <>{children}</>;
  }

  const isHome = pathname === "/home";
  const isChat = pathname === "/chat" || pathname.startsWith("/chat/");
  const isRegulasi = pathname === "/regulasi";
  const showSidebarToggle = isHome || isChat;
  const routeTitle = isChat ? chatTitle : (ROUTE_TITLES[pathname] ?? "Teman Kerja");

  return (
    <div className={`relative min-h-screen overflow-x-hidden flex flex-col font-sans w-full ${ isRegulasi ? "bg-gradient-to-b from-[#1f756c] via-[#539e95] to-[#d0e7e4] text-white" : "bg-[#FDFDFD] text-[#243d5c]" }`}>
      {!isRegulasi && (
        <div className="pointer-events-none fixed inset-0 overflow-hidden z-0">
          <div className="absolute top-16 -left-48 md:-top-40 md:-left-40 w-80 h-80 md:w-[600px] md:h-[600px] bg-[#aed9d4] rounded-full mix-blend-multiply filter blur-xl md:blur-[100px]" />
          <div className="absolute top-32 -left-4 md:top-40 md:-left-20 w-44 h-44 md:w-96 md:h-96 border-[0.5px] border-[#CCFBF1] rounded-full" />
          <div className="absolute top-64 -left-4 md:top-64 md:-left-10 w-20 h-20 md:w-72 md:h-72 border-[0.5px] border-[#0F766E] rounded-full" />
          <div className="absolute top-[40%] -right-20 md:-right-48 w-44 h-44 md:w-[700px] md:h-[700px] bg-[#fde3ba] rounded-full mix-blend-multiply filter blur-xl md:blur-[120px]" />
          <div className="absolute top-[40%] -right-12 md:-right-20 w-40 h-40 md:w-[500px] md:h-[500px] border-[0.5px] border-[#f8c78c] rounded-full" />
          <div className="absolute top-[28%] -right-20 md:-right-40 w-32 h-32 md:w-[600px] md:h-[600px] border-[0.5px] border-[#f8c78c] rounded-full" />
        </div>
      )}

      <div className="relative z-10 flex flex-col flex-1 w-full">
        <header className={`w-full px-5 md:px-10 pt-6 md:pt-10 flex justify-between items-center gap-3 ${ isRegulasi ? "mb-4 md:mb-6" : "mb-8 md:mb-12" }`}>
          <div className="flex items-center gap-3">
            {showSidebarToggle && (
              <button type="button" onClick={() => setDrawerOpen(true)} aria-label="Buka daftar percakapan" className="w-10 h-10 rounded-xl bg-transparent flex items-center justify-center text-[#0F766E] hover:bg-[#e3efee] transition-colors cursor-pointer flex-shrink-0">
                <List size={22} />
              </button>
            )}
            {isChat ? (
              <h1 className="text-lg md:text-xl font-bold text-[#1b365d]">{routeTitle}</h1>
            ) : (
              <Link href="/home" className={`text-xl md:text-2xl font-bold hover:opacity-80 transition-opacity ${ isRegulasi ? "text-white" : "text-[#1b365d]" }`}>{isHome ? "Teman Kerja" : routeTitle}</Link>
            )}
          </div>

          <Link href="/akun" className="flex items-center gap-2.5 md:gap-3 group" aria-label="Status sesi dan akun">
            <div className="text-right hidden sm:block">
              <p className={`text-[11px] ${ isRegulasi ? "text-white/75" : "text-slate-500" }`}>Mode saat ini</p>
              <p className={`text-sm font-semibold group-hover:underline ${ isRegulasi ? "text-white" : "text-[#1f7a71]" }`}>Tamu (Anonim)</p>
            </div>
            <div className={`w-10 h-10 md:w-11 md:h-11 rounded-full border flex items-center justify-center transition-colors ${ isRegulasi ? "border-white/80 text-white bg-white/10 group-hover:bg-white/20" : "border-[#1b756c] text-[#1b756c] bg-white group-hover:bg-[#e3efee]" }`}>
              <User size={20} />
            </div>
          </Link>
        </header>

        <main className="flex-1 flex flex-col w-full max-w-5xl mx-auto px-5 md:px-10 pb-32 md:pb-36">{children}</main>
      </div>

      <BottomNav />

      <HistoryDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <ChatHeaderProvider>
      <AppShellContent>{children}</AppShellContent>
    </ChatHeaderProvider>
  );
}