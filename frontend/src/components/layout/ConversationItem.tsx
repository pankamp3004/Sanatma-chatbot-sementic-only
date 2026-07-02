"use client";

import { useState } from "react";
import clsx from "clsx";
import type { Conversation } from "@/lib/types";

interface Props {
  conversation: Conversation;
  isActive: boolean;
  onSelect: () => void;
  onDelete: () => void;
}

export function ConversationItem({ conversation, isActive, onSelect, onDelete }: Props) {
  const [hovered, setHovered] = useState(false);

  const title = conversation.title || "New conversation";
  const date = new Date(conversation.updated_at).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
  });

  return (
    <div
      className={clsx(
        "group flex items-center gap-2 px-3 py-2.5 rounded-lg cursor-pointer transition-colors",
        isActive ? "bg-amber-100 text-amber-900" : "hover:bg-gray-100 text-gray-700"
      )}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onClick={onSelect}
    >
      <ChatBubbleIcon active={isActive} />

      <div className="flex-1 min-w-0">
        <p className="text-sm truncate font-medium">{title}</p>
        <p className="text-xs text-gray-400 mt-0.5">{date}</p>
      </div>

      {(hovered || isActive) && (
        <button
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          className="opacity-0 group-hover:opacity-100 flex-shrink-0 w-6 h-6 rounded hover:bg-red-100 flex items-center justify-center transition-all"
          title="Delete conversation"
        >
          <TrashIcon />
        </button>
      )}
    </div>
  );
}

function ChatBubbleIcon({ active }: { active: boolean }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke={active ? "#c97a2e" : "#9ca3af"}
      strokeWidth="2"
      className="flex-shrink-0"
    >
      <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z" />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#ef4444" strokeWidth="2">
      <polyline points="3 6 5 6 21 6" />
      <path d="M19 6l-1 14H6L5 6" />
      <path d="M10 11v6M14 11v6" />
      <path d="M9 6V4h6v2" />
    </svg>
  );
}
