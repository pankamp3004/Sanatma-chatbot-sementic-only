"use client";

import { useCallback, useRef } from "react";
import { useChatStore } from "@/store/chatStore";
import { streamChat } from "@/lib/api";
import type { Source, SSEEvent } from "@/lib/types";

const STREAM_TIMEOUT_MS = 120_000;

/** Steady reveal speed — ~360 chars/sec at 60fps, similar to ChatGPT. */
const CHARS_PER_FRAME = 6;
/** Catch up when the network outruns the display queue. */
const MAX_PENDING_BEFORE_CATCHUP = 240;
const CATCHUP_CHARS_PER_FRAME = 24;

export function useChat() {
  const isStreaming = useChatStore((s) => s.isStreaming);
  const abortRef = useRef<AbortController | null>(null);

  const tempIdRef = useRef("");
  const finalizedRef = useRef(false);
  const streamEndedRef = useRef(false);

  const pendingRef = useRef("");
  const pumpRafRef = useRef<number | null>(null);
  const finalizeRef = useRef<(() => void) | null>(null);

  const stopPump = useCallback(() => {
    if (pumpRafRef.current !== null) {
      cancelAnimationFrame(pumpRafRef.current);
      pumpRafRef.current = null;
    }
  }, []);

  const flushAllPending = useCallback((tempId: string) => {
    stopPump();
    const rest = pendingRef.current;
    pendingRef.current = "";
    if (rest) {
      useChatStore.getState().appendToken(tempId, rest);
    }
  }, [stopPump]);

  const startPump = useCallback((tempId: string) => {
    if (pumpRafRef.current !== null) return;

    const tick = () => {
      const pending = pendingRef.current;
      if (pending.length > 0) {
        const rate =
          pending.length > MAX_PENDING_BEFORE_CATCHUP
            ? CATCHUP_CHARS_PER_FRAME
            : CHARS_PER_FRAME;
        const slice = pending.slice(0, rate);
        pendingRef.current = pending.slice(slice.length);
        useChatStore.getState().appendToken(tempId, slice);
      }

      if (pendingRef.current.length > 0 || !streamEndedRef.current) {
        pumpRafRef.current = requestAnimationFrame(tick);
      } else {
        pumpRafRef.current = null;
        finalizeRef.current?.();
        finalizeRef.current = null;
      }
    };

    pumpRafRef.current = requestAnimationFrame(tick);
  }, []);

  const resetStreamState = useCallback(() => {
    stopPump();
    pendingRef.current = "";
    finalizedRef.current = false;
    streamEndedRef.current = false;
    finalizeRef.current = null;
    tempIdRef.current = "";
  }, [stopPump]);

  const sendMessage = useCallback(
    async (query: string) => {
      const store = useChatStore.getState();
      if (!query.trim() || store.isStreaming) return;

      abortRef.current?.abort();
      abortRef.current = new AbortController();

      const history = useChatStore
        .getState()
        .messages.filter((m) => !m.isStreaming)
        .map((m) => ({ role: m.role, content: m.content }));

      store.setStreaming(true);
      store.addUserMessage(query);
      const tempId = store.addAssistantPlaceholder();
      resetStreamState();
      tempIdRef.current = tempId;
      startPump(tempId);

      const { language, sessionId, cerebrasApiKey, activeConversationId } =
        useChatStore.getState();

      let pendingSources: Source[] = [];
      let pendingConversationId = activeConversationId ?? "";
      let pendingMessageId = tempId;

      const completeTurn = (
        finalId: string,
        conversationId: string,
        sources: Source[],
      ) => {
        if (finalizedRef.current) return;
        finalizedRef.current = true;
        stopPump();
        flushAllPending(tempId);
        useChatStore.getState().finalizeAssistantMessage(
          tempId,
          finalId,
          conversationId,
          sources,
        );
        useChatStore.getState().setStreaming(false);
        void useChatStore.getState().refreshConversationList();
      };

      const scheduleEndOfStream = () => {
        streamEndedRef.current = true;
        finalizeRef.current = () => {
          completeTurn(pendingMessageId, pendingConversationId, pendingSources);
        };
        if (pendingRef.current.length === 0 && pumpRafRef.current === null) {
          completeTurn(pendingMessageId, pendingConversationId, pendingSources);
        }
      };

      const timeoutId = window.setTimeout(() => {
        if (!finalizedRef.current) {
          abortRef.current?.abort();
          pendingRef.current += "\n\n⚠️ Response timed out. Please try again.";
          streamEndedRef.current = true;
          startPump(tempId);
        }
      }, STREAM_TIMEOUT_MS);

      try {
        await streamChat(
          {
            query,
            conversation_id: activeConversationId ?? undefined,
            language,
            session_id: sessionId,
            chat_history: history,
            cerebras_api_key: cerebrasApiKey ?? undefined,
          },
          (event: SSEEvent) => {
            const s = useChatStore.getState();
            switch (event.type) {
              case "intent":
                s.setIntent(
                  tempId,
                  event.intent,
                  event.search_query,
                  event.scripture,
                );
                break;

              case "token":
                pendingRef.current += event.content;
                startPump(tempId);
                break;

              case "sources":
                pendingSources = event.sources ?? [];
                break;

              case "done": {
                if (event.sources && event.sources.length > 0) {
                  pendingSources = event.sources;
                }
                pendingConversationId = event.conversation_id;
                pendingMessageId = event.message_id || tempId;
                if (!s.activeConversationId) {
                  s.setActiveConversation(event.conversation_id);
                }
                scheduleEndOfStream();
                break;
              }

              case "error": {
                pendingRef.current += `\n\n⚠️ ${event.message}`;
                scheduleEndOfStream();
                break;
              }
            }
          },
          abortRef.current.signal,
        );
      } catch (err: unknown) {
        if ((err as Error)?.name !== "AbortError") {
          pendingRef.current += "\n\n⚠️ Connection error. Please try again.";
        }
        scheduleEndOfStream();
        startPump(tempId);
      } finally {
        window.clearTimeout(timeoutId);
        if (!streamEndedRef.current) {
          scheduleEndOfStream();
          startPump(tempId);
        }
      }
    },
    [flushAllPending, resetStreamState, startPump, stopPump],
  );

  const stopStream = useCallback(() => {
    abortRef.current?.abort();
    const tempId = tempIdRef.current;
    streamEndedRef.current = true;
    if (tempId) {
      flushAllPending(tempId);
      useChatStore.getState().finalizeAssistantMessage(
        tempId,
        tempId,
        useChatStore.getState().activeConversationId ?? "",
        [],
      );
    }
    finalizedRef.current = true;
    useChatStore.getState().setStreaming(false);
  }, [flushAllPending]);

  return { sendMessage, stopStream, isStreaming };
}
