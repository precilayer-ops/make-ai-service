"""AWS S3 storage helpers for uploading AI attachments and fetching quote/CAD assets."""

from __future__ import annotations

from datetime import datetime
import logging
import os
import re
from typing import Any, Dict, Optional, Tuple
from urllib.parse import unquote, urlparse
import uuid

import boto3
from botocore.config import Config
from config import settings

logger = logging.getLogger("make_ai_service.s3")

CAD_EXTENSIONS = {".stp", ".step"}
DOC_IMAGE_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
NC_PROGRAM_EXTENSIONS = {".nc", ".gcode"}
ALLOWED_EXTENSIONS = CAD_EXTENSIONS | DOC_IMAGE_EXTENSIONS | NC_PROGRAM_EXTENSIONS

MAX_CAD_BYTES = 50 * 1024 * 1024       # 50 MB limit for 3D STEP files
MAX_DOC_IMAGE_BYTES = 20 * 1024 * 1024  # 20 MB limit for PDF blueprints & images

_s3_client: Any = None


def is_s3_configured() -> bool:
    """Return True only when explicit S3 credentials and quotation bucket are configured."""
    ak = (settings.AWS_ACCESS_KEY_ID or "").strip()
    sk = (settings.AWS_SECRET_ACCESS_KEY or "").strip()
    bucket = (settings.S3_QUOTATION_BUCKET or "").strip()
    if not ak or not sk or not bucket:
        return False
    if ak.startswith("your_") or sk.startswith("your_"):
        return False
    return True


def _get_s3_client():
    global _s3_client
    if _s3_client is None:
        cfg = Config(
            connect_timeout=10,
            read_timeout=30,
            retries={"max_attempts": 3},
            s3={"us_east_1_regional_endpoint": "regional"},
        )
        _s3_client = boto3.client(
            "s3",
            region_name=(settings.AWS_REGION or "us-east-1").strip(),
            aws_access_key_id=(settings.AWS_ACCESS_KEY_ID or "").strip(),
            aws_secret_access_key=(settings.AWS_SECRET_ACCESS_KEY or "").strip(),
            config=cfg,
        )
    return _s3_client


def sanitize_filename(filename: str) -> str:
    """Strip path traversal components and non-portable filename characters."""
    base = os.path.basename((filename or "upload.bin").replace("\\", "/"))
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return cleaned or "upload.bin"


def max_bytes_for_extension(ext: str) -> int:
    return MAX_CAD_BYTES if ext.lower() in CAD_EXTENSIONS else MAX_DOC_IMAGE_BYTES


def validate_upload_metadata(filename: str) -> Tuple[str, str, int]:
    """Validate upload filename extension and return (safe_filename, ext, max_bytes)."""
    safe_name = sanitize_filename(filename)
    ext = os.path.splitext(safe_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{ext or 'none'}'. Allowed types: {allowed_str}")
    return safe_name, ext, max_bytes_for_extension(ext)


def extract_s3_location(file_info: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """Extract (bucket, key) from a message file dictionary or presigned S3 URL."""
    s3_key = (file_info.get("s3_key") or "").strip()
    s3_bucket = (file_info.get("s3_bucket") or settings.S3_QUOTATION_BUCKET or "").strip() or None
    if s3_key:
        return s3_bucket, s3_key

    url = (file_info.get("url") or "").strip()
    if url.startswith("http://") or url.startswith("https://"):
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        if ".s3" in host and "amazonaws.com" in host:
            bucket_part = host.split(".s3")[0]
            key_part = unquote(parsed.path.lstrip("/"))
            if bucket_part and key_part:
                return bucket_part, key_part
    return None, None


def generate_presigned_url(
    s3_key: str,
    bucket: Optional[str] = None,
    expires_in: int = 900,
) -> Optional[str]:
    """Generate a temporary 15-minute presigned GET URL for an S3 object."""
    if not is_s3_configured():
        return None
    target_bucket = (bucket or settings.S3_QUOTATION_BUCKET or "").strip()
    if not target_bucket or not s3_key:
        return None
    client = _get_s3_client()
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": target_bucket, "Key": s3_key},
        ExpiresIn=expires_in,
    )


def upload_bytes(
    data: bytes,
    filename: str,
    content_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Stream validated bytes directly to AWS S3 under ai_uploads/{tenant}/{yyyy}/{mm}/..."""
    if not is_s3_configured():
        raise RuntimeError("AWS S3 is not configured")

    safe_name = sanitize_filename(filename)
    now = datetime.utcnow()
    tenant = (settings.INSTANCE_NAME or "pipl").strip().lower()
    unique_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
    s3_key = f"ai_uploads/{tenant}/{now:%Y}/{now:%m}/{unique_name}"
    target_bucket = (settings.S3_QUOTATION_BUCKET or "").strip()

    client = _get_s3_client()
    put_kwargs: Dict[str, Any] = {
        "Bucket": target_bucket,
        "Key": s3_key,
        "Body": data,
    }
    if content_type:
        put_kwargs["ContentType"] = content_type

    client.put_object(**put_kwargs)
    presigned = generate_presigned_url(s3_key, bucket=target_bucket, expires_in=900)
    logger.info(f"Uploaded AI attachment to s3://{target_bucket}/{s3_key} ({len(data)} bytes)")

    return {
        "filename": unique_name,
        "s3_bucket": target_bucket,
        "s3_key": s3_key,
        "url": presigned or f"s3://{target_bucket}/{s3_key}",
    }


def download_bytes(s3_key: str, bucket: Optional[str] = None) -> bytes:
    """Download object bytes cleanly from AWS S3."""
    if not is_s3_configured():
        raise RuntimeError("AWS S3 is not configured")
    target_bucket = (bucket or settings.S3_QUOTATION_BUCKET or "").strip()
    if not target_bucket or not s3_key:
        raise ValueError("Missing S3 bucket or key")
    client = _get_s3_client()
    resp = client.get_object(Bucket=target_bucket, Key=s3_key)
    return resp["Body"].read()


def find_latest_ai_upload_key(filename_or_key: str, bucket: Optional[str] = None) -> Optional[Tuple[str, str]]:
    """
    Resolve an uploaded file name or key inside S3 `ai_uploads/{tenant}/` to `(bucket, key)`.
    Accepts full `ai_uploads/...` keys or plain uploaded filenames like `085DAP11.stp`.
    """
    if not is_s3_configured() or not filename_or_key:
        return None
    target_bucket = (bucket or settings.S3_QUOTATION_BUCKET or "").strip()
    clean = filename_or_key.strip().split("?")[0]
    if clean.startswith("ai_uploads/"):
        return target_bucket, clean

    base = sanitize_filename(clean).lower()
    base_no_ext = os.path.splitext(base)[0]
    tenant = (settings.INSTANCE_NAME or "pipl").strip().lower()
    prefix = f"ai_uploads/{tenant}/"

    try:
        client = _get_s3_client()
        paginator = client.get_paginator("list_objects_v2")
        matches = []
        for page in paginator.paginate(Bucket=target_bucket, Prefix=prefix):
            for obj in page.get("Contents", []):
                key = obj.get("Key", "")
                key_name = os.path.basename(key).lower()
                if (
                    key_name == base
                    or key_name.endswith(f"_{base}")
                    or (base_no_ext and base_no_ext in key_name and key_name.endswith((".stp", ".step")))
                ):
                    matches.append((obj.get("LastModified"), key))
        if matches:
            matches.sort(key=lambda item: item[0] or datetime.min, reverse=True)
            return target_bucket, matches[0][1]
    except Exception as e:
        logger.warning(f"S3 prefix lookup failed for {filename_or_key}: {e}")
    return None
