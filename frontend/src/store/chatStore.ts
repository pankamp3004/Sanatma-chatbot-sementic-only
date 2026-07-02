/**
 * Global Zustand store.
 *
 * Manages:
 *  - sessionId (localStorage UUID, identifies the anonymous user)
 *  - activeConversationId
 *  - messages for the active conversation
 *  - isStreaming flag
 *  - language preference (en | hi)
 *  - custom cerebras API key (optional)
 *  - conversations sidebar list
 */

import { create } from "zustand";
import { v4 as uuidv4 } from "uuid";
import type { Conversation, Language, Message, Source, Intent } from "@/lib/types";
import { fetchConversations } from "@/lib/api";

interface ChatState {
  // Session
  sessionId: string;

  // Conversations
  conversations: Conversation[];
  activeConversationId: string | null;

  // Messages for active conversation
  messages: Message[];

  // Streaming state
  isStreaming: boolean;

  // Settings
  language: Language;
  cerebrasApiKey: string | null;

  // Actions
  initSession: () => void;
  setLanguage: (lang: Language) => void;
  setCerebrasApiKey: (key: string | null) => void;
  setConversations: (convos: Conversation[]) => void;
  setActiveConversation: (id: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addUserMessage: (content: string) => Message;
  addAssistantPlaceholder: () => string; // returns temp id
  appendToken: (tempId: string, token: string) => void;
  setIntent: (
    tempId: string,
    intent: Intent,
    searchQuery?: string,
    scripture?: string,
  ) => void;
  finalizeAssistantMessage: (
    tempId: string,
    finalId: string,
    conversationId: string,
    sources: Source[]
  ) => void;
  setStreaming: (v: boolean) => void;
  prependConversation: (convo: Conversation) => void;
  updateConversationTitle: (id: string, title: string) => void;
  removeConversation: (id: string) => void;
  /** Re-fetch from API (ORDER BY updated_at DESC) — call after send / new chat */
  refreshConversationList: () => Promise<void>;
}

export const useChatStore = create<ChatState>((set, get) => ({
  sessionId: "",
  conversations: [],
  activeConversationId: null,
  messages: [],
  isStreaming: false,
  language: "en",
  cerebrasApiKey: null,

  initSession: () => {
    if (typeof window === "undefined") return;
    let id = localStorage.getItem("sanatma_session_id");
    if (!id) {
      id = uuidv4();
      localStorage.setItem("sanatma_session_id", id);
    }
    const savedLang = localStorage.getItem("sanatma_language") as Language | null;
    const savedKey = localStorage.getItem("sanatma_cerebras_key") || null;
    set({ sessionId: id, language: savedLang ?? "en", cerebrasApiKey: savedKey });
  },

  setLanguage: (lang) => {
    localStorage.setItem("sanatma_language", lang);
    set({ language: lang });
  },

  setCerebrasApiKey: (key) => {
    if (key) localStorage.setItem("sanatma_cerebras_key", key);
    else localStorage.removeItem("sanatma_cerebras_key");
    set({ cerebrasApiKey: key });
  },

  setConversations: (convos) => set({ conversations: convos }),

  setActiveConversation: (id) => set({ activeConversationId: id }),

  setMessages: (messages) => set({ messages }),

  addUserMessage: (content) => {
    const msg: Message = {
      id: uuidv4(),
      conversation_id: get().activeConversationId ?? "",
      role: "user",
      content,
      sources: [],
      intent: null,
      search_query: null,
      created_at: new Date().toISOString(),
    };
    set((s) => ({ messages: [...s.messages, msg] }));
    return msg;
  },

  addAssistantPlaceholder: () => {
    const tempId = `temp-${uuidv4()}`;
    const msg: Message = {
      id: tempId,
      conversation_id: get().activeConversationId ?? "",
      role: "assistant",
      content: "",
      sources: [],
      intent: null,
      search_query: null,
      created_at: new Date().toISOString(),
      isStreaming: true,
      statusText: undefined,
    };
    set((s) => ({ messages: [...s.messages, msg] }));
    return tempId;
  },

  appendToken: (tempId, token) => {
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === tempId
          ? { ...m, content: m.content + token, statusText: undefined }
          : m
      ),
    }));
  },

  setIntent: (tempId, intent, searchQuery, scripture?) => {
    let statusText: string | undefined;
    if (intent === "RETRIEVAL" && searchQuery) {
      statusText = `Searching scriptures for: "${searchQuery}"`;
    } else if (intent === "DIRECT") {
      statusText = "Composing response…";
    } else {
      statusText = "Checking scope…";
    }
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === tempId ? { ...m, intent, search_query: searchQuery ?? null, statusText } : m
      ),
    }));
  },

  finalizeAssistantMessage: (tempId, finalId, conversationId, sources) => {
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === tempId
          ? {
              ...m,
              id: finalId,
              conversation_id: conversationId,
              sources,
              isStreaming: false,
              statusText: undefined,
            }
          : m
      ),
    }));
  },

  setStreaming: (v) => set({ isStreaming: v }),

  prependConversation: (convo) =>
    set((s) => ({ conversations: [convo, ...s.conversations] })),

  updateConversationTitle: (id, title) =>
    set((s) => ({
      conversations: s.conversations.map((c) =>
        c.id === id ? { ...c, title } : c
      ),
    })),

  removeConversation: (id) =>
    set((s) => ({
      conversations: s.conversations.filter((c) => c.id !== id),
      activeConversationId:
        s.activeConversationId === id ? null : s.activeConversationId,
      messages: s.activeConversationId === id ? [] : s.messages,
    })),

  refreshConversationList: async () => {
    const sid = get().sessionId;
    if (!sid) return;
    try {
      const convos = await fetchConversations(sid);
      set({ conversations: convos });
    } catch {
      /* ignore */
    }
  },
}));
