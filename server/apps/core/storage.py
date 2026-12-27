"""Private S3/MinIO storage helpers."""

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


def generate_presigned_download_url(
    key: str, expires_in: int = 3600, filename: str | None = None
) -> str:
    client = get_s3_client()
    params = {"Bucket": settings.MINIO_BUCKET, "Key": key}
    if filename:
        params["ResponseContentDisposition"] = f'attachment; filename="{filename}"'
    return client.generate_presigned_url(
        "get_object", Params=params, ExpiresIn=expires_in
    )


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
    return client.generate_presigned_post(
        Bucket=settings.MINIO_BUCKET,
        Key=key,
        Fields=fields,
        Conditions=conditions,
        ExpiresIn=expires_in,
    )
