"use client";

import { memo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Props {
  content: string;
  /** When true, appends a virtual newline so block markdown (##, lists) parses live. */
  isStreaming?: boolean;
}

/** Helps react-markdown parse headings/lists on the current in-progress line. */
function prepareStreamingMarkdown(content: string, isStreaming: boolean): string {
  if (!isStreaming || !content) return content;
  return content.endsWith("\n") ? content : `${content}\n`;
}

export const MarkdownRenderer = memo(function MarkdownRenderer({
  content,
  isStreaming = false,
}: Props) {
  const markdown = prepareStreamingMarkdown(content, isStreaming);

  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        // Headings
        h1: ({ children }) => (
          <h1 className="text-xl font-bold mt-4 mb-2 text-gray-900">{children}</h1>
        ),
        h2: ({ children }) => (
          <h2 className="text-lg font-semibold mt-3 mb-1 text-gray-800">{children}</h2>
        ),
        h3: ({ children }) => (
          <h3 className="text-base font-semibold mt-2 mb-1 text-gray-800">{children}</h3>
        ),
        // Paragraphs
        p: ({ children }) => (
          <p className="mb-3 leading-relaxed last:mb-0">{children}</p>
        ),
        // Lists
        ul: ({ children }) => (
          <ul className="list-disc list-inside mb-3 space-y-1">{children}</ul>
        ),
        ol: ({ children }) => (
          <ol className="list-decimal list-inside mb-3 space-y-1">{children}</ol>
        ),
        li: ({ children }) => (
          <li className="leading-relaxed">{children}</li>
        ),
        // Code
        code: ({ children, className }) => {
          const isBlock = className?.includes("language-");
          if (isBlock) {
            return (
              <pre className="bg-gray-100 rounded-lg p-3 mb-3 overflow-x-auto text-sm font-mono">
                <code>{children}</code>
              </pre>
            );
          }
          return (
            <code className="bg-gray-100 text-amber-700 rounded px-1 py-0.5 text-sm font-mono">
              {children}
            </code>
          );
        },
        // Blockquote (verse citations often appear here)
        blockquote: ({ children }) => (
          <blockquote className="border-l-4 border-amber-400 pl-4 py-1 my-2 italic text-gray-600 bg-amber-50 rounded-r">
            {children}
          </blockquote>
        ),
        // Links
        a: ({ href, children }) => (
          <a
            href={href}
            target="_blank"
            rel="noreferrer"
            className="text-amber-600 underline"
          >
            {children}
          </a>
        ),
        // Bold / Strong
        strong: ({ children }) => (
          <strong className="font-semibold text-gray-900">{children}</strong>
        ),
        // Horizontal rule
        hr: () => <hr className="my-4 border-gray-200" />,
      }}
    >
      {markdown}
    </ReactMarkdown>
  );
});
