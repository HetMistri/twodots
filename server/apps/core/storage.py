"""Private S3/MinIO storage helpers."""

import urllib.parse
from dataclasses import dataclass

import boto3
from botocore.config import Config
from django.conf import settings


@dataclass
class PresignedUpload:
    url: str
    fields: dict
    key: str


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=getattr(settings, "MINIO_ENDPOINT", "") or None,
        aws_access_key_id=settings.MINIO_ACCESS_KEY or None,
        aws_secret_access_key=settings.MINIO_SECRET_KEY or None,
        region_name=getattr(settings, "AWS_S3_REGION_NAME", "") or "us-east-1",
        use_ssl=settings.MINIO_USE_SSL,
        config=Config(signature_version="s3v4"),
    )


def _sanitize_filename(filename: str | None) -> str | None:
    """Sanitize a filename for the Content-Disposition header.

    Returns ``None`` when no filename should be sent (``None`` or empty
    input). Strips quotes, semicolons, backslashes and control characters
    that can break or inject the disposition header. Rejects path traversal
    / absolute-path remnants by raising ``ValueError``.
    """
    if filename is None:
        return None
    name = filename.strip()
    if not name:
        return None
    # Drop control characters (and DEL).
    name = "".join(ch for ch in name if 32 <= ord(ch) < 127)
    # Drop characters that can break or inject the disposition header.
    name = name.replace('"', "").replace(";", "").replace("\\", "")
    name = name.strip()
    if not name:
        return None
    # Reject traversal / absolute-path remnants and path separators.
    if "/" in name or name in (".", "..") or name.startswith("/"):
        raise ValueError("Unsafe filename.")
    return name


def _is_ascii(name: str) -> bool:
    try:
        name.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def generate_presigned_download_url(
    key: str, expires_in: int = 3600, filename: str | None = None
) -> str:
    client = get_s3_client()
    params = {"Bucket": settings.MINIO_BUCKET, "Key": key}
    if filename:
        clean = _sanitize_filename(filename)
        if clean is not None:
            # Prefer RFC 5987 for non-ASCII or altered names; keep the legacy
            # quoted form for already-safe ASCII input so behavior is unchanged
            # for already-sanitized callers (e.g. upstream-sanitized CV names).
            if clean != filename or not _is_ascii(clean):
                params["ResponseContentDisposition"] = (
                    "attachment; filename*=UTF-8''"
                    + urllib.parse.quote(clean, safe="")
                )
            else:
                params["ResponseContentDisposition"] = f'attachment; filename="{clean}"'
    url = client.generate_presigned_url(
        "get_object", Params=params, ExpiresIn=expires_in
    )
    # boto3 builds the presigned URL from endpoint_url (MINIO_ENDPOINT, e.g.
    # http://minio:9000), which a browser cannot reach from localhost. Swap
    # the internal endpoint for the browser-accessible public endpoint while
    # keeping MINIO_ENDPOINT for all server-side S3 operations.
    public_endpoint = (
        getattr(settings, "MINIO_PUBLIC_ENDPOINT", None)
        or settings.MINIO_ENDPOINT
    )
    if public_endpoint and public_endpoint != settings.MINIO_ENDPOINT:
        url = url.replace(settings.MINIO_ENDPOINT, public_endpoint)
    return url


def generate_presigned_upload_url(
    key: str,
    content_type: str,
    expires_in: int = 3600,
    max_bytes: int | None = None,
):
    client = get_s3_client()
    conditions = [{"Content-Type": content_type}]
    fields = {"Content-Type": content_type}
    if max_bytes:
        conditions.append(["content-length-range", 1, max_bytes])
    result = client.generate_presigned_post(
        Bucket=settings.MINIO_BUCKET,
        Key=key,
        Fields=fields,
        Conditions=conditions,
        ExpiresIn=expires_in,
    )
    # boto3 builds the presigned URL from endpoint_url (MINIO_ENDPOINT, e.g.
    # http://minio:9000), which a browser cannot reach from localhost. Swap
    # the internal endpoint for the browser-accessible public endpoint while
    # keeping MINIO_ENDPOINT for all server-side S3 operations.
    public_endpoint = (
        getattr(settings, "MINIO_PUBLIC_ENDPOINT", None)
        or settings.MINIO_ENDPOINT
    )
    if public_endpoint and public_endpoint != settings.MINIO_ENDPOINT:
        result["url"] = result["url"].replace(
            settings.MINIO_ENDPOINT, public_endpoint
        )
    return result
