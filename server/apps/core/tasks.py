"""Background tasks for the ``core`` app.

``send_notification_email`` and ``health_check_task`` are intentionally kept
intact. This module also implements ``cleanup_expired_uploads``, which removes
expired ``UploadIntent`` rows and their orphaned private-storage objects.
"""

import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.core.storage import get_s3_client

logger = logging.getLogger("twodots.tasks")

# Objects touched within this window are never swept as orphans, so in-flight
# direct PUTs are never deleted mid-upload. Configurable per deployment.
_ORPHAN_GRACE_SECONDS = int(
    getattr(settings, "UPLOAD_ORPHAN_GRACE_SECONDS", 24 * 60 * 60)
)

# Storage prefixes that may hold upload-intent objects. Configurable per
# deployment; defaults cover the CV upload prefix used by the employee flow,
# the quarantine prefix referenced in the architecture, and private employee
# profile-picture uploads.
_UPLOAD_PREFIXES = tuple(
    getattr(
        settings,
        "UPLOAD_CLEANUP_PREFIXES",
        ("cv/", "quarantine/", "profile-pictures/"),
    )
)


def _list_objects(client, bucket, prefix):
    """Yield object dicts under ``prefix`` (paginated)."""
    paginator = client.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            yield obj


def _protected_object_keys():
    """Keys that must never be treated as orphans: every UploadIntent
    ``object_key``/``validated_key``, every validated CV stored through
    ``EmployeeCV.s3_key``, and every active employee profile picture and
    thumbnail key. Keeping keys of non-expired intents protected guarantees we
    never delete objects whose intent is not expired."""
    protected = set()
    from apps.core.models import UploadIntent

    for object_key, validated_key in UploadIntent.objects.all().values_list(
        "object_key", "validated_key"
    ):
        if object_key:
            protected.add(object_key)
        if validated_key:
            protected.add(validated_key)
    try:
        from apps.employees.models import EmployeeCV

        for s3_key in EmployeeCV.objects.all().values_list("s3_key", flat=True):
            if s3_key:
                protected.add(s3_key)
    except Exception:  # employees app is always installed; be defensive anyway
        logger.debug(
            "cleanup_expired_uploads: could not load EmployeeCV protected keys"
        )
    try:
        from apps.employees.models import EmployeeProfile

        for picture_key, thumbnail_key in EmployeeProfile.objects.all().values_list(
            "profile_picture_key", "profile_picture_thumbnail_key"
        ):
            if picture_key:
                protected.add(picture_key)
            if thumbnail_key:
                protected.add(thumbnail_key)
    except Exception:  # employees app is always installed; be defensive anyway
        logger.debug("cleanup_expired_uploads: could not load EmployeeProfile protected keys")
    return protected


def _s3_resources():
    """Best-effort S3 client/bucket for cleanup.

    Returns ``(client, bucket, False)`` when storage is reachable, or
    ``(None, None, True)`` when it is unavailable so the task can still delete
    expired intent rows and retry object cleanup on the next run.
    """
    try:
        client = get_s3_client()
        bucket = getattr(settings, "MINIO_BUCKET", None) or "twodots"
        # Probe the bucket: a missing/misconfigured backend must not crash the
        # whole task.
        client.list_objects_v2(Bucket=bucket, MaxKeys=1)
        return client, bucket, False
    except Exception as exc:  # storage is optional for row cleanup
        logger.warning(
            "cleanup_expired_uploads: storage unavailable, skipping S3 cleanup: %s",
            exc,
        )
        return None, None, True


def _delete_object(client, bucket, key, summary):
    """Delete one object; record failures in ``summary``.

    Returns ``True`` when the delete call succeeded, ``False`` otherwise. The
    caller owns the success counters so intent objects and orphans are
    counted separately.
    """
    try:
        client.delete_object(Bucket=bucket, Key=key)
        logger.debug("cleanup_expired_uploads: deleted object %s", key)
        return True
    except Exception as exc:  # retry on the next run
        summary["s3_errors"] += 1
        summary["errors"].append(
            f"delete_object_failed:{key}:{type(exc).__name__}"
        )
        logger.warning(
            "cleanup_expired_uploads: failed to delete object %s: %s",
            key,
            exc,
        )
        return False


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def cleanup_expired_uploads(self):
    """Delete expired upload intents and orphaned private-storage objects.

    Behavior:
    * Locks (``select_for_update``) and deletes ``UploadIntent`` rows in a
      non-terminal status (``initiated``/``validated``/``failed``) whose
      ``expires_at`` is in the past, plus any lingering ``expired`` rows.
      Rows are marked ``EXPIRED`` before they are deleted.
    * Deletes each deleted intent's ``object_key`` and ``validated_key`` from
      object storage.
    * Sweeps the configured upload prefixes (default ``cv/``, ``quarantine/``,
      and ``profile-pictures/``) for objects that match no
      ``UploadIntent.object_key/validated_key``, no ``EmployeeCV.s3_key``, and
      no ``EmployeeProfile.profile_picture_key``/
      ``profile_picture_thumbnail_key``, deleting only objects older than the
      orphan grace age so in-flight uploads are never removed mid-transfer.
    * Is idempotent and safe to run concurrently: row locks serialize
      concurrent runs on databases that support ``SELECT ... FOR UPDATE``
      (SQLite ignores the clause), and object deletion is idempotent.

    Returns a summary dict with counts of marked/deleted intents, deleted
    objects, deleted orphans, skipped recent orphans, and S3 errors.
    """
    now = timezone.now()
    from apps.core.models import UploadIntent

    Expired = UploadIntent.Status.EXPIRED
    NonTerminal = (
        UploadIntent.Status.INITIATED,
        UploadIntent.Status.VALIDATED,
        UploadIntent.Status.FAILED,
    )

    summary = {
        "status": "ok",
        "expired_rows_marked": 0,
        "expired_rows_deleted": 0,
        "s3_objects_deleted": 0,
        "orphans_deleted": 0,
        "orphans_skipped_recent": 0,
        "s3_errors": 0,
        "s3_unavailable": False,
        "errors": [],
    }

    # --- 1. Expire and delete abandoned intent rows ---------------------
    # Protected keys are computed BEFORE the rows are deleted so the objects
    # of expiring intents remain protected during the orphan sweep (they are
    # deleted explicitly in step 2 and never re-swept as orphans).
    protected = _protected_object_keys()

    with transaction.atomic():
        rows = (
            UploadIntent.objects.filter(
                Q(status__in=NonTerminal, expires_at__lt=now) | Q(status=Expired)
            )
            .select_for_update()
            .order_by("pk")
        )

        locked = list(rows)
        keys_to_delete = []
        for row in locked:
            if row.object_key:
                keys_to_delete.append(row.object_key)
            if row.validated_key:
                keys_to_delete.append(row.validated_key)

        # Mark expiration before deletion so the transition is recorded even
        # if a crash intervenes; the row is still removed below.
        non_expired = [row for row in locked if row.status != Expired]
        summary["expired_rows_marked"] = len(non_expired)
        if non_expired:
            UploadIntent.objects.filter(pk__in=[row.pk for row in non_expired]).update(
                status=Expired
            )

        summary["expired_rows_deleted"] = len(locked)
        UploadIntent.objects.filter(pk__in=[row.pk for row in locked]).delete()

    # --- 2. Delete expired intents' storage objects ---------------------
    client, bucket, s3_unavailable = _s3_resources()
    if s3_unavailable:
        summary["s3_unavailable"] = True
        summary["errors"].append("storage_unavailable")
    else:
        for key in keys_to_delete:
            if _delete_object(client, bucket, key, summary):
                summary["s3_objects_deleted"] += 1

    # --- 3. Orphan sweep under the private upload prefixes --------------
    if not s3_unavailable:
        cutoff = now - timedelta(seconds=_ORPHAN_GRACE_SECONDS)
        for prefix in _UPLOAD_PREFIXES:
            try:
                for obj in _list_objects(client, bucket, prefix):
                    key = obj.get("Key")
                    if not key or key in protected:
                        continue
                    last_modified = obj.get("LastModified")
                    if last_modified is None or last_modified >= cutoff:
                        summary["orphans_skipped_recent"] += 1
                        continue
                    if _delete_object(client, bucket, key, summary):
                        summary["orphans_deleted"] += 1
            except Exception as exc:  # one bad prefix must not abort the run
                summary["s3_errors"] += 1
                summary["errors"].append(
                    f"prefix_scan_failed:{prefix}:{type(exc).__name__}"
                )
                logger.warning(
                    "cleanup_expired_uploads: prefix scan failed for %s: %s",
                    prefix,
                    exc,
                )

    logger.info(
        "cleanup_expired_uploads: marked=%s deleted=%s s3_objects_deleted=%s "
        "orphans_deleted=%s orphans_skipped_recent=%s s3_errors=%s "
        "s3_unavailable=%s errors=%s",
        summary["expired_rows_marked"],
        summary["expired_rows_deleted"],
        summary["s3_objects_deleted"],
        summary["orphans_deleted"],
        summary["orphans_skipped_recent"],
        summary["s3_errors"],
        summary["s3_unavailable"],
        len(summary["errors"]),
    )
    return summary


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def send_notification_email(self, subject, message, recipient_list, from_email=None):
    from django.conf import settings
    from django.core.mail import send_mail

    send_mail(
        subject=subject,
        message=message,
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        recipient_list=recipient_list,
        fail_silently=False,
    )
    logger.info("Email sent to %s: %s", recipient_list, subject)
    return f"sent:{len(recipient_list)}"


@shared_task(bind=True)
def health_check_task(self):
    logger.debug("Health check task executed")
    return "healthy"
