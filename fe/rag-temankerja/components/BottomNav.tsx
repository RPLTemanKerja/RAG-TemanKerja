"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  Home,
  LogIn,
  MessageCircle,
  Settings,
} from "lucide-react";
import {
  BOTTOM_NAV_ITEMS,
  isNavItemActive,
  type NavIconKey,
} from "@/lib/navigation";

function NavIcon({ icon, size }: { icon: NavIconKey; size: number }) {
  switch (icon) {
    case "settings":
      return <Settings size={size} />;
    case "laws":
      return <BookOpen size={size} />;
    case "home":
      return <Home size={size} />;
    case "chat":
      return <MessageCircle size={size} />;
    case "auth":
      return <LogIn size={size} />;
  }
}

export function BottomNav() {
  const pathname = usePathname() || "/";

  return (
    <nav aria-label="Navigasi utama" className="fixed bottom-0 left-0 w-full h-[88px] md:h-[96px] bg-[#1f7a71] rounded-t-3xl md:rounded-t-[3rem] flex justify-center z-30 shadow-2xl">
      <div className="w-full max-w-2xl grid grid-cols-5 items-center px-3 md:px-6 h-full">
        {BOTTOM_NAV_ITEMS.map((item) => {
          const active = isNavItemActive(pathname, item);
          if (active) {
            return (
              <div key={item.id} className="relative flex flex-col items-center justify-end h-full pb-2">
                <div className="absolute -top-7 md:-top-9 bg-[#fdfdfd] p-1.5 md:p-2 rounded-full shadow-md">
                  <Link href={item.href} aria-current="page" aria-label={item.label} className="w-14 h-14 md:w-16 md:h-16 bg-[#f39c12] rounded-full flex items-center justify-center text-white shadow-lg hover:scale-105 transition-transform">
                    <NavIcon icon={item.icon} size={28} />
                  </Link>
                </div>
                <span className="text-white text-[11px] md:text-xs font-medium mt-auto">
                  {item.label}
                </span>
              </div>
            );
          }

          return (
            <div key={item.id} className="flex flex-col items-center justify-center">
              <Link href={item.href} aria-label={item.label} className="w-11 h-11 md:w-13 md:h-13 bg-[#cce3e1] rounded-full flex items-center justify-center text-[#1f7a71] hover:bg-white transition-colors">
                <NavIcon icon={item.icon} size={22} />
              </Link>
            </div>
          );
        })}
      </div>
    </nav>
  );
}