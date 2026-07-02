"use client";

import { useState, useRef, KeyboardEvent } from "react";
import { Spinner } from "@/components/ui/Spinner";

interface Props {
  onSend: (query: string) => void;
  onStop: () => void;
  isStreaming: boolean;
  language: "en" | "hi";
}

const PLACEHOLDER = {
  en: "Ask about scriptures, life wisdom, personal challenges…",
  hi: "शास्त्रों, जीवन ज्ञान, या अपनी समस्या के बारे में पूछें…",
};

export function ChatInput({ onSend, onStop, isStreaming, language }: Props) {
  const [value, setValue] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    const q = value.trim();
    if (!q || isStreaming) return;
    onSend(q);
    setValue("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInput = () => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 160) + "px";
  };

  return (
    <div className="border-t border-gray-200 bg-white px-4 py-3">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-end gap-2 bg-gray-50 border border-gray-300 rounded-2xl px-4 py-2 focus-within:border-amber-400 focus-within:ring-2 focus-within:ring-amber-100 transition-all">
          <textarea
            ref={textareaRef}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={handleKeyDown}
            onInput={handleInput}
            placeholder={PLACEHOLDER[language]}
            rows={1}
            className="flex-1 bg-transparent resize-none outline-none text-sm text-gray-800 placeholder-gray-400 py-1.5 max-h-40"
            disabled={false}
          />

          {isStreaming ? (
            <button
              onClick={onStop}
              className="flex-shrink-0 w-8 h-8 rounded-full bg-red-100 hover:bg-red-200 flex items-center justify-center transition-colors"
              title="Stop"
            >
              <StopIcon />
            </button>
          ) : (
            <button
              onClick={handleSend}
              disabled={!value.trim()}
              className="flex-shrink-0 w-8 h-8 rounded-full bg-amber-600 hover:bg-amber-700 disabled:bg-gray-200 disabled:cursor-not-allowed flex items-center justify-center transition-colors"
              title="Send (Enter)"
            >
              <SendIcon />
            </button>
          )}
        </div>
        <p className="text-center text-xs text-gray-400 mt-2">
          Wisdom from Indian scriptures · Shift+Enter for new line
        </p>
      </div>
    </div>
  );
}

function SendIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5">
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  );
}

function StopIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="#dc2626">
      <rect x="6" y="6" width="12" height="12" rx="2" />
    </svg>
  );
}
