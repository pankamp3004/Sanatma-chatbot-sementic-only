"use client";

import { useState } from "react";
import type { Source } from "@/lib/types";

interface Props {
  sources: Source[];
}

export function SourcesPanel({ sources }: Props) {
  const [open, setOpen] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-2 border border-gray-200 rounded-lg overflow-hidden text-sm">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-3 py-2 bg-gray-50 hover:bg-gray-100 transition-colors text-gray-600 font-medium"
      >
        <span className="flex items-center gap-1.5">
          <BookIcon />
          {sources.length} source{sources.length > 1 ? "s" : ""}
        </span>
        <ChevronIcon open={open} />
      </button>

      {open && (
        <div className="divide-y divide-gray-100">
          {sources.map((src, i) => (
            <div key={i} className="px-3 py-2 bg-white hover:bg-gray-50">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs text-gray-500 truncate">
                  {src.chunk_id}
                </span>
                {src.score != null && (
                  <span className="text-xs text-gray-400 shrink-0">
                    {(src.score * 100).toFixed(0)}% match
                  </span>
                )}
              </div>
              {(src.chapter != null || src.verse != null) && (
                <div className="mt-0.5 text-amber-700 text-xs font-medium">
                  {src.chapter != null && `Chapter ${src.chapter}`}
                  {src.chapter != null && src.verse != null && " · "}
                  {src.verse != null && `Verse ${src.verse}`}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function BookIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M4 19.5A2.5 2.5 0 016.5 17H20" />
      <path d="M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z" />
    </svg>
  );
}

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      className={`transition-transform ${open ? "rotate-180" : ""}`}
    >
      <polyline points="6 9 12 15 18 9" />
    </svg>
  );
}
