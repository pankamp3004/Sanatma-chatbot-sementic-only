"use client";

import { useCallback, useEffect } from "react";
import { useChatStore } from "@/store/chatStore";
import {
  fetchConversations,
  fetchMessages,
  deleteConversation,
} from "@/lib/api";

export function useConversations() {
  const conversations      = useChatStore((s) => s.conversations);
  const activeConversationId = useChatStore((s) => s.activeConversationId);
  const sessionId          = useChatStore((s) => s.sessionId);

  // ── Load conversation list once when session is ready ─────────────────
  const loadConversations = useCallback(async () => {
    const id = useChatStore.getState().sessionId;
    if (!id) return;
    try {
      const convos = await fetchConversations(id);
      useChatStore.getState().setConversations(convos);
    } catch {
      // Backend offline — keep empty list, UI still works
    }
  }, []); // stable — no deps change

  useEffect(() => {
    if (sessionId) loadConversations();
  }, [sessionId]); // only re-run when sessionId becomes available

  // ── Select a conversation and load its messages ────────────────────────
  const selectConversation = useCallback(async (id: string) => {
    const { activeConversationId: current, setActiveConversation, setMessages } =
      useChatStore.getState();
    if (id === current) return;
    setActiveConversation(id);
    setMessages([]);
    try {
      const msgs = await fetchMessages(id);
      useChatStore.getState().setMessages(msgs);
    } catch {
      useChatStore.getState().setMessages([]);
    }
  }, []);

  // ── Start a fresh chat ─────────────────────────────────────────────────
  const startNewChat = useCallback(() => {
    const st = useChatStore.getState();
    st.setActiveConversation(null);
    st.setMessages([]);
    // Refresh sidebar so the thread you left shows with correct title/order
    void st.refreshConversationList();
  }, []);

  // ── Delete a conversation ──────────────────────────────────────────────
  const removeConversation = useCallback(async (id: string) => {
    const { sessionId: sid, removeConversation: remove } = useChatStore.getState();
    try {
      await deleteConversation(id, sid);
      remove(id);
    } catch {
      // Fail silently
    }
  }, []);

  return {
    conversations,
    activeConversationId,
    selectConversation,
    startNewChat,
    removeConversation,
    loadConversations,
  };
}
