import React, { Suspense } from "react";
import { ChatWorkspace } from "@/components/ChatWorkspace";

export default function ChatPage() {
  return (
    <Suspense
      fallback={
        <div className="flex-1 flex items-center justify-center text-sm text-slate-500">
          Memuat ruang konsultasi...
        </div>
      }
    >
      <ChatWorkspace />
    </Suspense>
  );
}
