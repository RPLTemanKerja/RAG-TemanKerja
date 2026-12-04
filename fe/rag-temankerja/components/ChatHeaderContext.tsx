"use client";

import React, { createContext, useContext, useState } from "react";

interface ChatHeaderContextValue {
  chatTitle: string;
  setChatTitle: (title: string) => void;
}

const ChatHeaderContext = createContext<ChatHeaderContextValue>({
  chatTitle: "Chat baru",
  setChatTitle: () => {},
});

export function ChatHeaderProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [chatTitle, setChatTitle] = useState("Chat baru");

  return (
    <ChatHeaderContext.Provider value={{ chatTitle, setChatTitle }}>
      {children}
    </ChatHeaderContext.Provider>
  );
}

export function useChatHeader() {
  return useContext(ChatHeaderContext);
}