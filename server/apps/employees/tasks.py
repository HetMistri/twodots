"""Celery tasks for CV processing."""

import logging
import os
import tempfile

from celery import shared_task
from django.conf import settings
from django.db import transaction

from apps.core.audit import record_audit
from apps.core.storage import get_s3_client
from apps.employees.models import EmployeeCV
from apps.employees.services import _iter_body_chunks

logger = logging.getLogger("twodots.employees.tasks")


def _mark_failed(cv_id):
    """Mark a CV extraction as failed, clearing any stale ML suggestions."""
    try:
        with transaction.atomic():
            fresh = EmployeeCV.objects.select_for_update().get(pk=cv_id)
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
        model_version = (
            getattr(settings, "ML_MODEL_NAME", None) if best is not None else None
        )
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
        _mark_failed(cv_id)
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
