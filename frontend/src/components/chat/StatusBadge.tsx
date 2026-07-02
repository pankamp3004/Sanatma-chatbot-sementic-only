"use client";

import { Spinner } from "@/components/ui/Spinner";

interface Props {
  text: string;
}

export function StatusBadge({ text }: Props) {
  return (
    <div className="flex items-center gap-2 text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-full px-3 py-1.5 w-fit animate-pulse">
      <Spinner size={14} />
      <span className="truncate max-w-xs">{text}</span>
    </div>
  );
}
