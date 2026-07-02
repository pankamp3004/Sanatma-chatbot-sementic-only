"""
Create the Pinecone serverless index (idempotent — safe to re-run).

Usage:
    python -m ingestion.setup_pinecone
    python -m ingestion.setup_pinecone --recreate   # delete + recreate index
"""

from __future__ import annotations

import argparse
import time

from pinecone import Pinecone, ServerlessSpec

from config.constants import PINECONE_INDEX_METRIC
from config.settings import (
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
    PINECONE_CLOUD,
    PINECONE_REGION,
    EMBEDDING_DIMENSION,
    validate_ingestion,
)


def setup_index(recreate: bool = False):
    validate_ingestion()
    pc = Pinecone(api_key=PINECONE_API_KEY)

    existing = [i.name for i in pc.list_indexes()]

    if recreate and PINECONE_INDEX_NAME in existing:
        print(f"[pinecone] Deleting index '{PINECONE_INDEX_NAME}' ...")
        pc.delete_index(PINECONE_INDEX_NAME)
        for _ in range(60):
            names = [i.name for i in pc.list_indexes()]
            if PINECONE_INDEX_NAME not in names:
                break
            time.sleep(2)
        print("[pinecone] Index deleted.")

    existing = [i.name for i in pc.list_indexes()]
    if PINECONE_INDEX_NAME in existing:
        print(f"[pinecone] Index '{PINECONE_INDEX_NAME}' already exists — skipping create.")
    else:
        print(
            f"[pinecone] Creating index '{PINECONE_INDEX_NAME}' "
            f"(dim={EMBEDDING_DIMENSION}, metric={PINECONE_INDEX_METRIC}) ..."
        )
        pc.create_index(
            name=PINECONE_INDEX_NAME,
            dimension=EMBEDDING_DIMENSION,
            metric=PINECONE_INDEX_METRIC,
            spec=ServerlessSpec(cloud=PINECONE_CLOUD, region=PINECONE_REGION),
        )
        print("[pinecone] Index created.")

    index = pc.Index(PINECONE_INDEX_NAME)
    stats = index.describe_index_stats()
    print(f"[pinecone] Stats: {stats}")
    return index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Setup Pinecone index for Sanatma")
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Delete existing index and create a fresh one",
    )
    args = parser.parse_args()
    setup_index(recreate=args.recreate)
