"use client";

import { useEffect } from "react";
import { Sidebar } from "@/components/layout/Sidebar";
import { ChatWindow } from "@/components/chat/ChatWindow";
import { ChatInput } from "@/components/chat/ChatInput";
import { useChatStore } from "@/store/chatStore";
import { useChat } from "@/hooks/useChat";

export default function ChatPage() {
  const initSession = useChatStore((s) => s.initSession);
  const messages    = useChatStore((s) => s.messages);
  const language    = useChatStore((s) => s.language);
  const { sendMessage, stopStream, isStreaming } = useChat();

  useEffect(() => {
    initSession();
  }, [initSession]);

  return (
    <div className="flex h-full">
      <Sidebar />
      <main className="flex flex-col flex-1 min-w-0 h-full">
        <ChatWindow messages={messages} onSend={sendMessage} />
        <ChatInput
          onSend={sendMessage}
          onStop={stopStream}
          isStreaming={isStreaming}
          language={language}
        />
      </main>
    </div>
  );
}
