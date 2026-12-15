"""Ensure the private object-storage bucket exists (local dev bootstrap).

Used by the Compose ``minio-init`` service. Production buckets are
provisioned outside the application (IaC); this command is a local-dev
convenience and is safe to re-run (idempotent).
"""

import time

from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.management.base import BaseCommand

from apps.core.storage import get_s3_client


class Command(BaseCommand):
    help = "Create the configured object-storage bucket if it does not exist."

    def handle(self, *args, **options):
        bucket = settings.MINIO_BUCKET
        client = get_s3_client()

        # Wait for the storage server to accept connections (Compose orders
        # this after the healthcheck, but be tolerant of slow starts).
        for attempt in range(30):
            try:
                client.list_buckets()
                break
            except (BotoCoreError, ClientError):
                if attempt == 29:
                    raise
                time.sleep(2)

        try:
            client.head_bucket(Bucket=bucket)
            self.stdout.write(f"Bucket '{bucket}' already exists.")
            return
        except ClientError as exc:
            code = exc.response["Error"]["Code"]
            if code not in ("404", "NoSuchBucket"):
                raise

        client.create_bucket(Bucket=bucket)
        self.stdout.write(self.style.SUCCESS(f"Created bucket '{bucket}'."))
