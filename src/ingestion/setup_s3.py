"""Ensure S3 bucket exists (MinIO locally, AWS in production)."""

from __future__ import annotations

from config.settings import S3_BUCKET_NAME, validate_ingestion
from storage.s3_client import ensure_bucket_exists


def main() -> None:
    validate_ingestion()
    ensure_bucket_exists(S3_BUCKET_NAME)
    print(f"[s3] Bucket ready: {S3_BUCKET_NAME}")


if __name__ == "__main__":
    main()
