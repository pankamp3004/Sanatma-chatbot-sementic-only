"""
LangGraph RAG pipeline for the Sanatma chatbot.

Streaming flow (every user turn):
  LLM #1 — route_query: intent + search_query + namespace + chapter/verse filters
  Tool   — Pinecone semantic retrieval + S3 hydrate
  LLM #2 — stream final answer from retrieved context
"""

from typing import Optional

from typing_extensions import TypedDict
from langgraph.graph import StateGraph, END
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langsmith import traceable

from config.settings import TOP_K, DEFAULT_NAMESPACE
from core.llm import get_llm
from core.prompts import (
    get_system_prompt,
    get_chitchat_prompt,
    get_direct_history_prompt,
    get_rag_user_message,
    OUT_OF_SCOPE_RESPONSE,
)
from core.router import route_query
from retrieval.retriever import retrieve as pinecone_retrieve
from scripts.chunk_schema import get_text_field


# ── State ─────────────────────────────────────────────────────────────────

class RAGState(TypedDict, total=False):
    query: str
    chat_history: list
    # ── Router output ──────────────────────────────────────────────────────
    intent: str          # "RETRIEVAL" | "DIRECT" | "OUT_OF_SCOPE"
    search_query: str    # reformulated query used for retrieval (may differ from query)
    route_reason: str    # short explanation logged to LangSmith
    # ── Router retrieval filters ───────────────────────────────────────────
    namespace: str
    chapter_filter: Optional[int]
    verse_filter: Optional[int]
    want_sanskrit: bool
    response_language: str
    # ── Retrieval output ───────────────────────────────────────────────────
    retrieved_docs: list[dict]
    context: str
    sources: list[dict]
    # ── Generation output ──────────────────────────────────────────────────
    answer: str


# ── Node functions ────────────────────────────────────────────────────────

def route_node(state: RAGState) -> dict:
    """LLM #1 — intent, search query, namespace, Gita chapter/verse filters."""
    routing = route_query(
        state["query"],
        get_llm(streaming=False),
        chat_history=state.get("chat_history") or [],
    )
    ns = routing.get("namespace") or state.get("namespace", DEFAULT_NAMESPACE)
    return {
        "intent": routing["intent"],
        "search_query": routing["search_query"],
        "namespace": ns,
        "chapter_filter": routing.get("chapter"),
        "verse_filter": routing.get("verse"),
        "want_sanskrit": routing.get("want_sanskrit", False),
        "route_reason": routing.get("reason", ""),
    }


@traceable(name="build_rag_context", run_type="chain")
def retrieve_node(state: RAGState) -> dict:
    namespace = state.get("namespace", DEFAULT_NAMESPACE)
    chapter = state.get("chapter_filter")
    verse = state.get("verse_filter")

    top_k = TOP_K
    if chapter is not None and verse is not None:
        top_k = 3

    docs = pinecone_retrieve(
        query=state.get("search_query") or state["query"],
        top_k=top_k,
        namespace=namespace,
        chapter=chapter,
        verse=verse,
    )

    context = _format_context(
        docs,
        state.get("want_sanskrit", False),
        language=state.get("response_language", "en"),
    )

    sources = [
        {
            "chunk_id": d["chunk_id"],
            "chapter": d.get("chapter"),
            "verse": d.get("verse"),
            "score": d["score"],
        }
        for d in docs
    ]

    return {
        "retrieved_docs": docs,
        "context": context,
        "sources": sources,
    }


def _format_context(docs: list[dict], want_sanskrit: bool, language: str = "en") -> str:
    """Build a readable context block from hydrated S3 chunks."""
    include_hindi = language == "hi"
    include_english = language == "en"

    parts = []
    for d in docs:
        ch = d.get("chapter", "?")
        v = d.get("verse", "?")
        scripture = d.get("scripture") or d.get("namespace", "Scripture")
        chunk_type = d.get("chunk_type", "")
        type_suffix = f" ({chunk_type})" if chunk_type else ""
        header = f"--- {scripture}{type_suffix} · Ch. {ch}, V. {v} ---"
        lines = [header]

        san = get_text_field(d, "sanskrit_devanagari")
        if want_sanskrit and san:
            lines.append(f"Sanskrit: {san}")

        body = (d.get("text") or "").strip()
        if body:
            if " | " in body and (include_hindi or include_english):
                hi_part, _, en_part = body.partition(" | ")
                if include_hindi and hi_part.strip():
                    lines.append(f"Hindi: {hi_part.strip()}")
                if include_english and en_part.strip():
                    lines.append(f"English: {en_part.strip()}")
            else:
                lines.append(f"Passage: {body[:1200]}{'...' if len(body) > 1200 else ''}")
        else:
            if include_english:
                en = get_text_field(d, "english")
                if en:
                    lines.append(f"English: {en}")
            if include_hindi:
                hi = get_text_field(d, "hindi")
                if hi:
                    lines.append(f"Hindi: {hi}")

        parts.append("\n".join(lines))

    return "\n\n".join(parts)


def generate_node(state: RAGState) -> dict:
    llm = get_llm(streaming=False)
    lang = state.get("response_language", "en")

    docs = state.get("retrieved_docs", [])
    context = (
        _format_context(docs, state.get("want_sanskrit", False), language=lang)
        if docs
        else state.get("context", "")
    )

    system_msg = get_system_prompt(lang)
    human_msg = get_rag_user_message(lang).format(context=context, query=state["query"])
    messages = [
        SystemMessage(content=system_msg),
        HumanMessage(content=human_msg),
    ]

    response = llm.invoke(messages)
    return {"answer": response.content}


# ── Streaming helpers (LLM often emits multi-token strings per chunk) ─────

def _normalize_stream_chunk_content(chunk: object) -> str:
    """Coerce LangChain `.stream()` chunk content to a single string."""
    raw = getattr(chunk, "content", None)
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        parts: list[str] = []
        for block in raw:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                t = block.get("text")
                if isinstance(t, str):
                    parts.append(t)
            else:
                t = getattr(block, "text", None)
                if isinstance(t, str):
                    parts.append(t)
        return "".join(parts)
    return str(raw)


# ── Conversation history helper ───────────────────────────────────────────

_MAX_HISTORY_TURNS = 6


def _build_history_messages(
    chat_history: list[dict],
) -> list[HumanMessage | AIMessage]:
    if not chat_history:
        return []

    recent = chat_history[-(2 * _MAX_HISTORY_TURNS):]
    history_msgs: list[HumanMessage | AIMessage] = []
    for msg in recent:
        role = msg.get("role", "")
        content = (msg.get("content") or "").strip()
        if not content:
            continue
        if role == "user":
            history_msgs.append(HumanMessage(content=content))
        elif role == "assistant":
            history_msgs.append(AIMessage(content=content))
    return history_msgs


# ── Build the graph ───────────────────────────────────────────────────────

def build_rag_graph():
    builder = StateGraph(RAGState)

    builder.add_node("route", route_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("generate", generate_node)

    builder.set_entry_point("route")
    builder.add_edge("route", "retrieve")
    builder.add_edge("retrieve", "generate")
    builder.add_edge("generate", END)

    return builder.compile()


_graph = None


def get_rag_graph():
    global _graph
    if _graph is None:
        _graph = build_rag_graph()
    return _graph


# ── Public API ────────────────────────────────────────────────────────────

def ask(query: str, namespace: str = DEFAULT_NAMESPACE) -> dict:
    """Run the full RAG pipeline (non-streaming). Returns the final state."""
    graph = get_rag_graph()
    result = graph.invoke({"query": query, "namespace": namespace})
    return result


@traceable(name="sanatma_rag_turn", run_type="chain")
def _sanatma_rag_turn(
    query: str,
    namespace: str,
    language: str,
    chat_history: list[dict] | None = None,
    cerebras_api_key: str | None = None,
):
    """
    Sanatma turn pipeline:

      LLM #1 — route_query: intent, search_query, namespace, chapter/verse
      Tool   — semantic retrieval (if RETRIEVAL)
      LLM #2 — stream answer from tool results (or direct reply for DIRECT)
    """
    llm_router = get_llm(streaming=False, api_key=cerebras_api_key)
    llm_streamer = get_llm(streaming=True, api_key=cerebras_api_key)

    history_msgs = _build_history_messages(chat_history or [])

    routing = route_query(query, llm_router, chat_history=chat_history or [])
    intent = routing["intent"]
    search_query = routing["search_query"]
    scripture = routing["scripture"]
    reason = routing["reason"]
    pinecone_ns = routing["namespace"] or namespace or DEFAULT_NAMESPACE
    chapter = routing.get("chapter")
    verse = routing.get("verse")
    want_sanskrit = routing.get("want_sanskrit", False)

    intent_event: dict = {
        "type": "intent",
        "intent": intent,
        "reason": reason,
        "search_query": search_query,
    }
    if intent == "RETRIEVAL":
        intent_event["retrieval_backend"] = "pinecone"
        intent_event["scripture"] = scripture
        if chapter is not None:
            intent_event["chapter"] = chapter
        if verse is not None:
            intent_event["verse"] = verse
    yield intent_event

    if intent == "DIRECT":
        if history_msgs:
            system_content = get_direct_history_prompt(language)
        else:
            system_content = get_chitchat_prompt(language)
        messages = (
            [SystemMessage(content=system_content)]
            + history_msgs
            + [HumanMessage(content=query)]
        )
        for chunk in llm_streamer.stream(messages):
            piece = _normalize_stream_chunk_content(chunk)
            if piece:
                yield {"type": "token", "content": piece}
        yield {"type": "sources", "sources": []}
        return

    if intent == "OUT_OF_SCOPE":
        decline_msg = OUT_OF_SCOPE_RESPONSE.get(language, OUT_OF_SCOPE_RESPONSE["en"])
        yield {"type": "token", "content": decline_msg}
        yield {"type": "sources", "sources": []}
        return

    retrieve_state: RAGState = {
        "query": search_query,
        "namespace": pinecone_ns,
        "chapter_filter": chapter,
        "verse_filter": verse,
        "response_language": language,
        "want_sanskrit": want_sanskrit,
    }
    retrieve_result = retrieve_node(retrieve_state)
    context = retrieve_result["context"]
    sources = retrieve_result["sources"]

    system_msg = get_system_prompt(language)
    current_msg = get_rag_user_message(language).format(context=context, query=query)
    messages = (
        [SystemMessage(content=system_msg)]
        + history_msgs
        + [HumanMessage(content=current_msg)]
    )

    stream_config = {
        "metadata": {
            "intent": intent,
            "original_query": query,
            "search_query": search_query,
            "route_reason": reason,
            "scripture": scripture,
            "history_turns": len(history_msgs) // 2,
            "retrieval_sources": [s.get("chunk_id") for s in sources],
            "retrieval_context_chars": len(context),
            "pinecone_namespace": pinecone_ns,
            "chapter_filter": chapter,
            "verse_filter": verse,
            "want_sanskrit": want_sanskrit,
        }
    }

    for chunk in llm_streamer.stream(messages, config=stream_config):
        piece = _normalize_stream_chunk_content(chunk)
        if piece:
            yield {"type": "token", "content": piece}

    yield {"type": "sources", "sources": sources}


def ask_stream(
    query: str,
    namespace: str = DEFAULT_NAMESPACE,
    language: str = "en",
    chat_history: list[dict] | None = None,
    cerebras_api_key: str | None = None,
):
    """Generator that yields SSE token events for the assistant reply."""
    yield from _sanatma_rag_turn(query, namespace, language, chat_history, cerebras_api_key)
