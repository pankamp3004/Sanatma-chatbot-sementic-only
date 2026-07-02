"use client";

import { useEffect, useRef } from "react";
import { ChatMessage } from "@/components/chat/ChatMessage";
import type { Message } from "@/lib/types";

interface Props {
  messages: Message[];
  onSend: (query: string) => void;
}

export function ChatWindow({ messages, onSend }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center text-center px-6 py-12">
        <div className="w-16 h-16 rounded-full bg-amber-50 border-2 border-amber-200 flex items-center justify-center mb-4 text-3xl">
          ॐ
        </div>
        <h2 className="text-2xl font-semibold text-gray-800 mb-2">
          Sanatma — Wisdom of the Ages
        </h2>
        <p className="text-gray-500 max-w-md leading-relaxed">
          Ask about life challenges, spiritual questions, or explore the timeless wisdom of Indian scriptures.
        </p>
        <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-3 text-left max-w-xl w-full">
          {EXAMPLE_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              onClick={() => onSend(prompt)}
              className="border border-gray-200 rounded-xl px-4 py-3 text-sm text-gray-600 hover:bg-amber-50 hover:border-amber-300 cursor-pointer transition-colors text-left"
            >
              {prompt}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6">
      <div className="max-w-3xl mx-auto">
        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}

const EXAMPLE_PROMPTS = [
  "I feel overwhelmed by pressure at work. What does the Gita say?",
  "How do I deal with anger and frustration?",
  "Explain Verse 47 of Chapter 2",
  "What is the concept of dharma in daily life?",
];
