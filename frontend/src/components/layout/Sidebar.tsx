"use client";

import { useState } from "react";
import clsx from "clsx";
import { useChatStore } from "@/store/chatStore";
import { useConversations } from "@/hooks/useConversations";
import { ConversationItem } from "@/components/layout/ConversationItem";

export function Sidebar() {
  const language       = useChatStore((s) => s.language);
  const cerebrasApiKey = useChatStore((s) => s.cerebrasApiKey);
  const setLanguage       = useChatStore((s) => s.setLanguage);
  const setCerebrasApiKey = useChatStore((s) => s.setCerebrasApiKey);
  const {
    conversations,
    activeConversationId,
    selectConversation,
    startNewChat,
    removeConversation,
  } = useConversations();

  const [showAdvanced, setShowAdvanced] = useState(false);
  const [keyInput, setKeyInput] = useState(cerebrasApiKey ?? "");

  const handleSaveKey = () => {
    setCerebrasApiKey(keyInput.trim() || null);
  };

  return (
    <aside className="w-64 flex-shrink-0 bg-gray-50 border-r border-gray-200 flex flex-col h-full">
      {/* Header / Logo */}
      <div className="px-4 py-4 border-b border-gray-200">
        <div className="flex items-center gap-2 mb-3">
          <span className="text-2xl">ॐ</span>
          <div>
            <h1 className="font-bold text-gray-900 leading-tight">Sanatma</h1>
            <p className="text-xs text-gray-500">Indian Scriptures Guide</p>
          </div>
        </div>

        {/* New Chat button */}
        <button
          onClick={startNewChat}
          className="w-full flex items-center justify-center gap-2 bg-amber-600 hover:bg-amber-700 text-white text-sm font-medium rounded-lg px-3 py-2 transition-colors"
        >
          <PlusIcon />
          New Chat
        </button>
      </div>

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto py-2 px-2">
        {conversations.length === 0 ? (
          <p className="text-xs text-gray-400 text-center mt-4 px-4">
            No conversations yet. Start a new chat!
          </p>
        ) : (
          conversations.map((convo) => (
            <ConversationItem
              key={convo.id}
              conversation={convo}
              isActive={convo.id === activeConversationId}
              onSelect={() => selectConversation(convo.id)}
              onDelete={() => removeConversation(convo.id)}
            />
          ))
        )}
      </div>

      {/* Settings Footer */}
      <div className="border-t border-gray-200 px-4 py-3 space-y-3">
        {/* Language toggle */}
        <div>
          <p className="text-xs font-medium text-gray-500 uppercase tracking-wide mb-1.5">
            Language
          </p>
          <div className="flex rounded-lg overflow-hidden border border-gray-200">
            {(["en", "hi"] as const).map((lang) => (
              <button
                key={lang}
                onClick={() => setLanguage(lang)}
                className={clsx(
                  "flex-1 py-1.5 text-sm font-medium transition-colors",
                  language === lang
                    ? "bg-amber-600 text-white"
                    : "bg-white text-gray-600 hover:bg-gray-50"
                )}
              >
                {lang === "en" ? "EN" : "हि"}
              </button>
            ))}
          </div>
        </div>

        {/* Advanced settings */}
        <div>
          <button
            onClick={() => setShowAdvanced((v) => !v)}
            className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700 transition-colors"
          >
            <ChevronIcon open={showAdvanced} />
            Advanced
          </button>

          {showAdvanced && (
            <div className="mt-2 space-y-1.5">
              <label className="text-xs text-gray-500">Custom Cerebras key</label>
              <input
                type="password"
                value={keyInput}
                onChange={(e) => setKeyInput(e.target.value)}
                placeholder="csk-..."
                className="w-full border border-gray-300 rounded-md px-2 py-1.5 text-xs outline-none focus:border-amber-400"
              />
              <button
                onClick={handleSaveKey}
                className="w-full text-xs bg-gray-100 hover:bg-gray-200 rounded-md py-1.5 transition-colors text-gray-700"
              >
                Save Key
              </button>
              {cerebrasApiKey && (
                <p className="text-xs text-green-600">✓ Custom key active</p>
              )}
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}

function PlusIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <line x1="12" y1="5" x2="12" y2="19" />
      <line x1="5" y1="12" x2="19" y2="12" />
    </svg>
  );
}

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <svg
      width="12"
      height="12"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      className={`transition-transform ${open ? "rotate-90" : ""}`}
    >
      <polyline points="9 18 15 12 9 6" />
    </svg>
  );
}
