export type NavIconKey = "settings" | "laws" | "home" | "chat" | "auth";
export interface BottomNavItem {
  id: string;
  label: string;
  href: string;
  icon: NavIconKey;
  matchPrefixes: string[];
}

export const BOTTOM_NAV_ITEMS: BottomNavItem[] = [
  { id: "settings", label: "Pengaturan", href: "/pengaturan", icon: "settings", matchPrefixes: ["/pengaturan"], },
  { id: "laws", label: "Regulasi", href: "/regulasi", icon: "laws", matchPrefixes: ["/regulasi"], },
  { id: "home", label: "Beranda", href: "/home", icon: "home", matchPrefixes: ["/home"], },
  { id: "chat", label: "Chatbot", href: "/chat", icon: "chat", matchPrefixes: ["/chat"], },
  { id: "auth", label: "Akun", href: "/akun", icon: "auth", matchPrefixes: ["/akun"], },
];

export const DEFAULT_TOPIC_PROMPTS: string[] = [
  "PHK & Pesangon",
  "Kompensasi PKWT",
  "Upah & Lembur",
];

export function isNavItemActive(pathname: string, item: BottomNavItem): boolean {
  if (item.href === "/") {
    return pathname === "/";
  }
  return item.matchPrefixes.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
}