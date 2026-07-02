"use client";

import { MarkdownRenderer } from "@/components/ui/MarkdownRenderer";
import { StatusBadge } from "@/components/chat/StatusBadge";
import { SourcesPanel } from "@/components/chat/SourcesPanel";
import type { Message } from "@/lib/types";

interface Props {
  message: Message;
}

export function ChatMessage({ message }: Props) {
  const isUser = message.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end mb-4">
        <div className="max-w-[75%] bg-amber-600 text-white rounded-2xl rounded-tr-sm px-4 py-3 shadow-sm">
          <p className="leading-relaxed whitespace-pre-wrap">{message.content}</p>
        </div>
      </div>
    );
  }

  // Assistant message
  return (
    <div className="flex justify-start mb-4">
      <div className="flex gap-3 max-w-[85%]">
        {/* Avatar */}
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-amber-100 border border-amber-200 flex items-center justify-center mt-0.5">
          <OmIcon />
        </div>

        <div className="flex-1">
          {/* Status badge — shown while streaming before first token */}
          {message.isStreaming && message.content === "" && (
            <div className="mb-2">
              <StatusBadge
                text={message.statusText ?? "Composing response…"}
              />
            </div>
          )}

          {/* Message bubble — live markdown while streaming (ChatGPT-style) */}
          {(message.content || !message.isStreaming) && (
            <div className="bg-white border border-gray-200 rounded-2xl rounded-tl-sm px-4 py-3 shadow-sm">
              {message.content ? (
                <div className="text-gray-800 text-sm leading-relaxed">
                  <MarkdownRenderer
                    content={message.content}
                    isStreaming={message.isStreaming}
                  />
                  {message.isStreaming && (
                    <span
                      className="inline-block w-0.5 h-4 ml-0.5 bg-amber-500 animate-pulse align-text-bottom"
                      aria-hidden
                    />
                  )}
                </div>
              ) : (
                <div className="flex gap-1 py-1">
                  <span className="w-2 h-2 bg-gray-300 rounded-full animate-bounce [animation-delay:0ms]" />
                  <span className="w-2 h-2 bg-gray-300 rounded-full animate-bounce [animation-delay:150ms]" />
                  <span className="w-2 h-2 bg-gray-300 rounded-full animate-bounce [animation-delay:300ms]" />
                </div>
              )}
            </div>
          )}

          {/* Sources panel */}
          {!message.isStreaming && message.sources && message.sources.length > 0 && (
            <div className="mt-1">
              <SourcesPanel sources={message.sources} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function OmIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="16"
      height="16"
      fill="none"
      stroke="#c97a2e"
      strokeWidth="1.5"
    >
      <text
        x="12"
        y="17"
        textAnchor="middle"
        fontSize="14"
        fontFamily="serif"
        fill="#c97a2e"
        stroke="none"
      >
        ॐ
      </text>
    </svg>
  );
}
