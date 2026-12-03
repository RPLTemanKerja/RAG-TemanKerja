import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { AppShell } from "@/components/AppShell";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Teman Kerja",
  description:
    "Asisten informasi hukum ketenagakerjaan Indonesia berbasis regulasi terverifikasi, draf aduan, dan rujukan LBH.",
  icons: {
    icon: [{ url: "/logo.webp", type: "image/webp" }],
    apple: "/logo.webp",
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="id" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-[#FDFDFD] text-[#243d5c]">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}