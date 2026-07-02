"""E5-aware embedding helpers."""

from __future__ import annotations

from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings

from config.settings import (
    E5_PASSAGE_PREFIX,
    E5_QUERY_PREFIX,
    EMBEDDING_MODEL,
)


class E5Embeddings(HuggingFaceEmbeddings):
    """Wraps HuggingFaceEmbeddings with E5 query/passage prefixes."""

    def embed_query(self, text: str) -> list[float]:
        return super().embed_query(f"{E5_QUERY_PREFIX}{text}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        prefixed = [f"{E5_PASSAGE_PREFIX}{t}" for t in texts]
        return super().embed_documents(prefixed)


@lru_cache(maxsize=1)
def get_embedding_model() -> HuggingFaceEmbeddings:
    return E5Embeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed document/passage texts (used in ingestion)."""
    model = get_embedding_model()
    return model.embed_documents(texts)


def embed_query(text: str) -> list[float]:
    """Embed a search query."""
    return get_embedding_model().embed_query(text)
