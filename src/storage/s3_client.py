"""S3-compatible object storage (MinIO locally, AWS S3 in production)."""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from typing import Any

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

from config.settings import (
    S3_ACCESS_KEY_ID,
    S3_BUCKET_NAME,
    S3_ENDPOINT_URL,
    S3_REGION,
    S3_SECRET_ACCESS_KEY,
)

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_s3_client() -> BaseClient:
    kwargs: dict[str, Any] = {
        "service_name": "s3",
        "region_name": S3_REGION,
        "aws_access_key_id": S3_ACCESS_KEY_ID,
        "aws_secret_access_key": S3_SECRET_ACCESS_KEY,
    }
    if S3_ENDPOINT_URL:
        kwargs["endpoint_url"] = S3_ENDPOINT_URL
    return boto3.client(**kwargs)


def ensure_bucket_exists(bucket: str | None = None) -> None:
    """Create the bucket if missing (idempotent)."""
    bucket = bucket or S3_BUCKET_NAME
    client = get_s3_client()
    try:
        client.head_bucket(Bucket=bucket)
        logger.info("S3 bucket %s exists", bucket)
    except ClientError:
        create_kwargs: dict[str, Any] = {"Bucket": bucket}
        if S3_REGION and S3_REGION != "us-east-1" and not S3_ENDPOINT_URL:
            create_kwargs["CreateBucketConfiguration"] = {
                "LocationConstraint": S3_REGION
            }
        client.create_bucket(**create_kwargs)
        logger.info("Created S3 bucket %s", bucket)


def put_chunk_json(s3_key: str, payload: dict[str, Any], bucket: str | None = None) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    get_s3_client().put_object(
        Bucket=bucket or S3_BUCKET_NAME,
        Key=s3_key,
        Body=body,
        ContentType="application/json; charset=utf-8",
    )


def get_chunk_json(s3_key: str, bucket: str | None = None) -> dict[str, Any]:
    resp = get_s3_client().get_object(Bucket=bucket or S3_BUCKET_NAME, Key=s3_key)
    return json.loads(resp["Body"].read().decode("utf-8"))


def get_chunks_json_batch(
    s3_keys: list[str],
    bucket: str | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch multiple chunk payloads; skip missing keys gracefully."""
    bucket = bucket or S3_BUCKET_NAME
    client = get_s3_client()
    out: dict[str, dict[str, Any]] = {}
    for key in s3_keys:
        try:
            resp = client.get_object(Bucket=bucket, Key=key)
            out[key] = json.loads(resp["Body"].read().decode("utf-8"))
        except ClientError as exc:
            logger.warning("Failed to fetch s3://%s/%s: %s", bucket, key, exc)
    return out
