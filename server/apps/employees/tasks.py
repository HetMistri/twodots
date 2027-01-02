"""Celery tasks for CV processing."""

import hashlib
import logging
import os
import tempfile
import uuid

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.core.audit import record_audit
from apps.core.storage import get_s3_client
from apps.employees.models import EmployeeCV, EmployeeProfile
from apps.employees.services import _iter_body_chunks

logger = logging.getLogger("twodots.employees.tasks")


def _mark_failed(cv_id):
    """Mark a CV extraction as failed, clearing any stale ML suggestions."""
    try:
        with transaction.atomic():
            fresh = EmployeeCV.objects.select_for_update().get(pk=cv_id)
            if fresh.kind != EmployeeCV.Kind.UPLOADED:
                return False
            if fresh.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED:
                return False
            fresh.extraction_status = EmployeeCV.ExtractionStatus.FAILED
            fresh.error_code = "extraction_failed"
            fresh.suggested_category = None
            fresh.ml_suggested_category = None
            fresh.confidence = None
            fresh.ml_model_version = None
            fresh.save(
                update_fields=[
                    "extraction_status",
                    "error_code",
                    "suggested_category",
                    "ml_suggested_category",
                    "confidence",
                    "ml_model_version",
                    "updated_at",
                ]
            )
    except EmployeeCV.DoesNotExist:
        return False
    return True


@shared_task(bind=True, max_retries=2, default_retry_delay=120)
def extract_cv(self, cv_id):
    from apps.catalog.models import Subcategory
    from apps.employees.ml.matcher import match_categories
    from apps.employees.ml.parsers import parse_cv

    try:
        cv = EmployeeCV.objects.get(pk=cv_id)
    except EmployeeCV.DoesNotExist:
        return "cv_missing"
    if cv.kind != EmployeeCV.Kind.UPLOADED:
        return f"skipped:{cv.kind}"
    if cv.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED:
        return "skipped:confirmed"
    if cv.extraction_status not in (
        EmployeeCV.ExtractionStatus.QUEUED,
        EmployeeCV.ExtractionStatus.PROCESSING,
        EmployeeCV.ExtractionStatus.EXTRACTED,
    ):
        return f"skipped:{cv.extraction_status}"
    cv.extraction_status = EmployeeCV.ExtractionStatus.PROCESSING
    cv.save(update_fields=["extraction_status", "updated_at"])

    bucket = settings.MINIO_BUCKET
    tmp_path = None
    succeeded = False
    try:
        client = get_s3_client()
        obj = client.get_object(Bucket=bucket, Key=cv.s3_key)
        body = obj["Body"] if isinstance(obj, dict) else obj.Body
        fd, tmp_path = tempfile.mkstemp(
            suffix=os.path.splitext(cv.original_filename)[1]
        )
        os.close(fd)
        with open(tmp_path, "wb") as f:
            for chunk in _iter_body_chunks(body):
                f.write(chunk)
        parsed = parse_cv(tmp_path)
        text = parsed.pop("_text", "") or ""
        # Constrained matching against active subcategories only.
        active_cats = list(Subcategory.objects.filter(is_active=True))
        if not active_cats or not str(text).strip():
            best, conf = None, None
        else:
            try:
                best, conf = match_categories(text, active_cats)
            except Exception:
                logger.warning("extract_cv: model failure for cv %s", cv_id)
                best, conf = None, None
        extracted_fields = {
            "name": parsed.get("name", ""),
            "email": parsed.get("email", ""),
            "phone": parsed.get("phone", ""),
            "skills": parsed.get("skills", []),
            "experience": parsed.get("experience", []),
            "education": parsed.get("education", []),
        }
        model_version = getattr(settings, "ML_MODEL_NAME", None)
        skipped = False
        with transaction.atomic():
            fresh = EmployeeCV.objects.select_for_update().get(pk=cv_id)
            if fresh.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED:
                skipped = True
            else:
                update_fields = [
                    "suggested_category",
                    "ml_suggested_category",
                    "confidence",
                    "ml_model_version",
                    "extraction_status",
                ]
                # Only write extracted_fields when the stored row is still
                # empty, protecting employee corrections made via PATCH
                # while extraction was processing.
                if not fresh.extracted_fields:
                    fresh.extracted_fields = extracted_fields
                    update_fields.append("extracted_fields")
                fresh.suggested_category = best
                fresh.ml_suggested_category = best
                fresh.confidence = conf
                fresh.ml_model_version = model_version
                fresh.extraction_status = EmployeeCV.ExtractionStatus.EXTRACTED
                fresh.save(update_fields=[*update_fields, "updated_at"])
        if skipped:
            return "skipped:confirmed"
        succeeded = True
        # Audit is decoupled: its failure must not mark the CV FAILED or
        # clear the suggestion committed above.
        try:
            record_audit(
                actor=None,
                action="cv.extracted",
                target_type="employee_cv",
                target_id=cv_id,
                metadata={"category": getattr(best, "id", None), "confidence": conf},
            )
        except Exception:
            logger.warning("extract_cv: audit failed for cv %s", cv_id)
    except Exception:
        logger.warning("extract_cv: failed for cv %s", cv_id)
        try:
            _mark_failed(cv_id)
        except Exception:
            logger.warning("extract_cv: _mark_failed failed for cv %s", cv_id)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    return f"extracted:{cv_id}" if succeeded else f"failed:{cv_id}"


@shared_task(bind=True)
def recompute_completion(self, employee_id):
    from apps.employees.services import (
        recompute_completion as service_recompute_completion,
    )

    pct = service_recompute_completion(employee_id)
    if pct is None:
        return "profile_missing"
    return f"completion:{pct}"


def _cleanup_confirmed_uploaded_cvs(profile_id):
    """Best-effort delete of confirmed uploaded source CV objects.

    Only CONFIRMED uploaded rows without ``source_deleted_at`` are removed;
    in-flight QUEUED/PROCESSING/EXTRACTED uploads are never touched. Rows are
    retained with ``source_deleted_at`` set and ``is_current=False``.
    """
    rows = list(
        EmployeeCV.objects.filter(
            employee_id=profile_id,
            kind=EmployeeCV.Kind.UPLOADED,
            extraction_status=EmployeeCV.ExtractionStatus.CONFIRMED,
            source_deleted_at__isnull=True,
        ).order_by("pk")
    )
    if not rows:
        return
    bucket = getattr(settings, "MINIO_BUCKET", "twodots") or "twodots"
    try:
        client = get_s3_client()
    except Exception:
        logger.warning(
            "generate_profile_cv: source cleanup S3 client unavailable for profile %s",
            profile_id,
        )
        return
    for cv in rows:
        try:
            client.delete_object(Bucket=bucket, Key=cv.s3_key)
        except Exception:
            logger.warning(
                "generate_profile_cv: source CV delete failed for cv %s", cv.id
            )
            continue
        try:
            EmployeeCV.objects.filter(pk=cv.pk).update(
                source_deleted_at=timezone.now(),
                is_current=False,
                updated_at=timezone.now(),
            )
        except Exception:
            logger.warning(
                "generate_profile_cv: source CV metadata update failed for cv %s",
                cv.id,
            )


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def generate_profile_cv(self, profile_id, profile_version):
    from apps.employees.cv_render import (
        TEMPLATE_NAME,
        TEMPLATE_VERSION,
        render_profile_cv,
    )

    try:
        profile = EmployeeProfile.objects.get(pk=profile_id)
    except EmployeeProfile.DoesNotExist:
        return "profile_missing"
    if profile.confirmed_at is None:
        return "skipped:unconfirmed"
    if profile.profile_version != profile_version:
        return "skipped:stale"
    if EmployeeCV.objects.filter(
        employee=profile,
        kind=EmployeeCV.Kind.GENERATED,
        is_current=True,
        generation_status=EmployeeCV.GenerationStatus.READY,
        profile_version=profile_version,
    ).exists():
        return "skipped:exists"

    row_id = None
    created_this_attempt = False
    bucket = getattr(settings, "MINIO_BUCKET", "twodots") or "twodots"
    try:
        with transaction.atomic():
            locked_profile = EmployeeProfile.objects.select_for_update().get(
                pk=profile_id
            )
            if locked_profile.confirmed_at is None:
                return "skipped:unconfirmed"
            if locked_profile.profile_version != profile_version:
                return "skipped:stale"
            if EmployeeCV.objects.filter(
                employee=locked_profile,
                kind=EmployeeCV.Kind.GENERATED,
                is_current=True,
                generation_status=EmployeeCV.GenerationStatus.READY,
                profile_version=profile_version,
            ).exists():
                return "skipped:exists"

            existing = (
                EmployeeCV.objects.select_for_update()
                .filter(
                    employee=locked_profile,
                    kind=EmployeeCV.Kind.GENERATED,
                    profile_version=profile_version,
                )
                .exclude(generation_status=EmployeeCV.GenerationStatus.READY)
                .order_by("-version")
                .first()
            )
            if existing is not None:
                existing.generation_status = EmployeeCV.GenerationStatus.GENERATING
                existing.error_code = ""
                existing.template_name = TEMPLATE_NAME
                existing.template_version = TEMPLATE_VERSION
                existing.save(
                    update_fields=[
                        "generation_status",
                        "error_code",
                        "template_name",
                        "template_version",
                        "updated_at",
                    ]
                )
                row = existing
            else:
                max_version = (
                    EmployeeCV.objects.filter(employee=locked_profile).aggregate(
                        max_version=Max("version")
                    )["max_version"]
                    or 0
                )
                next_version = max_version + 1
                source_cv = (
                    EmployeeCV.objects.filter(
                        employee=locked_profile, kind=EmployeeCV.Kind.UPLOADED
                    )
                    .order_by("-version")
                    .first()
                )
                row = EmployeeCV.objects.create(
                    employee=locked_profile,
                    version=next_version,
                    s3_key=f"cv/{profile_id}/generated/{uuid.uuid4()}.pdf",
                    original_filename=f"twodots-profile-cv-v{next_version}.pdf",
                    mime_type="application/pdf",
                    size_bytes=0,
                    sha256="",
                    is_current=False,
                    extraction_status=EmployeeCV.ExtractionStatus.NOT_APPLICABLE,
                    kind=EmployeeCV.Kind.GENERATED,
                    generation_status=EmployeeCV.GenerationStatus.GENERATING,
                    template_name=TEMPLATE_NAME,
                    template_version=TEMPLATE_VERSION,
                    profile_version=profile_version,
                    source_cv=source_cv,
                    validated_at=None,
                )
                created_this_attempt = True
            row_id = row.id
            s3_key = row.s3_key
            cv_version = row.version

        render_profile = (
            EmployeeProfile.objects.select_related("user", "category", "subcategory")
            .prefetch_related("skills")
            .get(pk=profile_id)
        )
        thumbnail_bytes = None
        thumb_key = render_profile.profile_picture_thumbnail_key
        if thumb_key:
            try:
                client = get_s3_client()
                obj = client.get_object(Bucket=bucket, Key=thumb_key)
                body = obj["Body"] if isinstance(obj, dict) else obj.Body
                thumbnail_bytes = b"".join(_iter_body_chunks(body))
            except Exception:
                logger.warning(
                    "generate_profile_cv: thumbnail fetch failed for profile %s",
                    profile_id,
                )
                thumbnail_bytes = None

        pdf_bytes = render_profile_cv(render_profile, thumbnail_bytes=thumbnail_bytes)
        sha256 = hashlib.sha256(pdf_bytes).hexdigest()
        size_bytes = len(pdf_bytes)
        client = get_s3_client()
        client.put_object(
            Bucket=bucket,
            Key=s3_key,
            Body=pdf_bytes,
            ContentType="application/pdf",
        )

        stale = False
        with transaction.atomic():
            locked_row = EmployeeCV.objects.select_for_update().get(pk=row_id)
            locked_profile = EmployeeProfile.objects.select_for_update().get(
                pk=profile_id
            )
            if (
                locked_profile.confirmed_at is None
                or locked_profile.profile_version != profile_version
            ):
                stale = True
            else:
                EmployeeCV.objects.filter(
                    employee=locked_profile,
                    kind=EmployeeCV.Kind.GENERATED,
                    is_current=True,
                ).exclude(pk=row_id).update(is_current=False)
                generated_at = timezone.now()
                locked_row.is_current = True
                locked_row.validated_at = generated_at
                locked_row.generation_status = EmployeeCV.GenerationStatus.READY
                locked_row.generated_at = generated_at
                locked_row.size_bytes = size_bytes
                locked_row.sha256 = sha256
                locked_row.error_code = ""
                locked_row.template_name = TEMPLATE_NAME
                locked_row.template_version = TEMPLATE_VERSION
                locked_row.profile_version = profile_version
                locked_row.save(
                    update_fields=[
                        "is_current",
                        "validated_at",
                        "generation_status",
                        "generated_at",
                        "size_bytes",
                        "sha256",
                        "error_code",
                        "template_name",
                        "template_version",
                        "profile_version",
                        "updated_at",
                    ]
                )

        if stale:
            try:
                client.delete_object(Bucket=bucket, Key=s3_key)
            except Exception:
                logger.warning(
                    "generate_profile_cv: stale object delete failed for cv %s", row_id
                )
            if created_this_attempt:
                try:
                    EmployeeCV.objects.filter(pk=row_id, is_current=False).delete()
                except Exception:
                    logger.warning(
                        "generate_profile_cv: stale row delete failed for cv %s", row_id
                    )
            return "skipped:stale"

        try:
            _cleanup_confirmed_uploaded_cvs(profile_id)
        except Exception:
            logger.warning(
                "generate_profile_cv: source cleanup failed for profile %s", profile_id
            )
        try:
            record_audit(
                actor=None,
                action="cv.generated",
                target_type="employee_cv",
                target_id=row_id,
                metadata={
                    "cv_version": cv_version,
                    "profile_version": profile_version,
                    "template_name": TEMPLATE_NAME,
                    "template_version": TEMPLATE_VERSION,
                },
            )
        except Exception:
            logger.warning("generate_profile_cv: audit failed for cv %s", row_id)
        return f"generated:{row_id}"
    except Exception as exc:
        logger.warning(
            "generate_profile_cv: failed for profile %s version %s row %s",
            profile_id,
            profile_version,
            row_id,
        )
        if row_id is not None:
            try:
                with transaction.atomic():
                    failed_row = EmployeeCV.objects.select_for_update().get(pk=row_id)
                    if (
                        failed_row.generation_status
                        != EmployeeCV.GenerationStatus.READY
                    ):
                        failed_row.generation_status = (
                            EmployeeCV.GenerationStatus.FAILED
                        )
                        failed_row.error_code = "generation_failed"
                        failed_row.save(
                            update_fields=[
                                "generation_status",
                                "error_code",
                                "updated_at",
                            ]
                        )
            except Exception:
                logger.warning(
                    "generate_profile_cv: failed to mark cv %s failed", row_id
                )
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc)
        return "failed"
