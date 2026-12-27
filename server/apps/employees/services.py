"""Employee CV / extraction services."""

import hashlib
import io
import logging
import zipfile

from django.conf import settings
from django.core.cache import cache

from apps.core.exceptions import ValidationError
from apps.core.models import PlatformSetting
from apps.core.storage import get_s3_client
from apps.core.validators import sniff_mime_type
from apps.employees.models import EmployeeProfile

logger = logging.getLogger("twodots.employees.services")

_DOCX_MIME_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)
_DOCX_MAIN_PART_CONTENT_TYPE = _DOCX_MIME_TYPE + ".main+xml"


def _is_docx_zip(spooled):
    """Return True only for a zip carrying a real DOCX main part.

    Requires both ``word/document.xml`` and a ``[Content_Types].xml`` entry
    declaring the wordprocessingml main document content type. Any zipfile
    error yields False (fail closed). Never logs file contents.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(bytes(spooled))) as archive:
            names = archive.namelist()
            if "word/document.xml" not in names:
                return False
            if "[Content_Types].xml" not in names:
                return False
            content_types = archive.read("[Content_Types].xml").decode(
                "utf-8", errors="ignore"
            )
    except Exception:
        return False
    return _DOCX_MAIN_PART_CONTENT_TYPE in content_types


def _validation_failure(intent_id, message, fields):
    """Delete the upload intent (where known) and raise a 400 validation error."""
    if intent_id:
        cache.delete(f"cv_intent:{intent_id}")
    return ValidationError(message, fields=fields)


def _iter_body_chunks(body):
    """Yield ``bytes`` chunks from an S3 object body.

    Supports real boto3 streaming bodies (``read``), raw bytes, iterables of
    chunks, and bodies exposing only ``iter_chunks``.
    """
    if isinstance(body, (bytes, bytearray)):
        yield bytes(body)
        return
    read = getattr(body, "read", None)
    if callable(read):
        while True:
            chunk = read(8192)
            if not chunk:
                break
            if isinstance(chunk, str):
                chunk = chunk.encode()
            yield chunk
        return
    iter_chunks = getattr(body, "iter_chunks", None)
    if callable(iter_chunks):
        try:
            iterator = iter_chunks(chunk_size=8192)
        except TypeError:
            iterator = iter_chunks()
        for chunk in iterator:
            if isinstance(chunk, str):
                chunk = chunk.encode()
            yield chunk
        return
    for chunk in body:
        if isinstance(chunk, str):
            chunk = chunk.encode()
        yield chunk


def validate_uploaded_object(
    cached=None, *, intent_id=None, key=None, declared_content_type=None
):
    """Validate an uploaded CV object in storage against its upload intent.

    Order is fixed: HEAD the object (it must exist), check the real
    ``ContentLength`` against ``PlatformSetting.cv_max_size_bytes`` (and
    ``> 0``), stream the object computing SHA-256 while capturing its first
    bytes, then sniff the content and require the sniffed MIME type to equal
    the declared ``content_type`` exactly (no family allowance), with one
    exception: a declared DOCX sniffing as ``application/zip`` is accepted
    only when the spooled zip carries ``word/document.xml`` plus a
    ``[Content_Types].xml`` declaring the wordprocessingml main part.

    ``cached`` is the intent cache payload (a mapping with ``key`` and
    ``content_type``); ``key`` / ``declared_content_type`` may be supplied
    directly instead. On any failure the intent cache entry (when
    ``intent_id`` is known) is deleted, and
    ``apps.core.exceptions.ValidationError`` is raised with ``fields``.

    Returns ``{"size_bytes": int, "sha256": str, "mime_type": str}`` using
    only real values measured from the stored object.
    """
    cached = cached or {}
    if cached is None:
        cached = {}
    if not cached and intent_id:
        cached = cache.get(f"cv_intent:{intent_id}") or {}
    resolved_key = key or cached.get("key")
    declared = (
        (declared_content_type or cached.get("content_type") or "").strip().lower()
    )
    if not resolved_key or not declared:
        raise _validation_failure(
            intent_id,
            "Uploaded file could not be verified.",
            {"intent_id": "Invalid or expired intent."},
        )

    setting = PlatformSetting.objects.filter(pk=1).first()
    if setting is None:
        raise _validation_failure(
            intent_id,
            "Platform settings not initialized.",
            {"intent_id": "Platform settings not initialized."},
        )

    bucket = getattr(settings, "MINIO_BUCKET", "twodots") or "twodots"
    try:
        client = get_s3_client()
        head = client.head_object(Bucket=bucket, Key=resolved_key)
    except Exception:
        logger.warning("validate_uploaded_object: HEAD failed for intent %s", intent_id)
        raise _validation_failure(
            intent_id,
            "Uploaded file could not be verified.",
            {"intent_id": "Uploaded object not found."},
        ) from None

    try:
        size = int(head.get("ContentLength"))
    except (TypeError, ValueError, AttributeError):
        raise _validation_failure(
            intent_id,
            "Uploaded file could not be verified.",
            {"size_bytes": "Uploaded object size is unavailable."},
        ) from None
    if size <= 0:
        raise _validation_failure(
            intent_id,
            "Uploaded file is empty.",
            {"size_bytes": "Uploaded object is empty."},
        )
    if size > setting.cv_max_size_bytes:
        raise _validation_failure(
            intent_id,
            "File too large.",
            {"size_bytes": "Exceeds max size."},
        )

    sha = hashlib.sha256()
    prefix = b""
    streamed = 0
    # DOCX files sniff as application/zip on a truncated prefix, so for a
    # declared DOCX also spool the streamed bytes (HEAD already validated
    # the object size against cv_max_size_bytes) to verify the zip parts
    # below. PDFs are never spooled.
    spooled = bytearray() if declared == _DOCX_MIME_TYPE else None
    try:
        obj = client.get_object(Bucket=bucket, Key=resolved_key)
        body = obj["Body"] if isinstance(obj, dict) else obj.Body
        for chunk in _iter_body_chunks(body):
            if not chunk:
                continue
            sha.update(chunk)
            streamed += len(chunk)
            if spooled is not None:
                spooled.extend(chunk)
            if len(prefix) < 4096:
                prefix += chunk[: 4096 - len(prefix)]
    except Exception:
        logger.warning(
            "validate_uploaded_object: download failed for intent %s", intent_id
        )
        raise _validation_failure(
            intent_id,
            "Uploaded file could not be verified.",
            {"intent_id": "Uploaded object could not be read."},
        ) from None

    # O1: Bounded spool. The spooled DOCX bytes must not exceed the HEAD-
    # validated size or the platform max size. A stream that reports more
    # bytes than HEAD advertised is treated as a validation failure.
    if spooled is not None and (
        len(spooled) > size or len(spooled) > setting.cv_max_size_bytes
    ):
        raise _validation_failure(
            intent_id,
            "Uploaded file could not be verified.",
            {"size_bytes": "Streamed size exceeds HEAD-validated size."},
        )

    # O1: The total streamed length must not exceed the HEAD ContentLength.
    # A stream reporting more bytes than HEAD advertised is a validation
    # failure; a shorter stream still hashes what was actually read.
    if streamed > size:
        raise _validation_failure(
            intent_id,
            "Uploaded file could not be verified.",
            {"size_bytes": ("Streamed length exceeds HEAD ContentLength.")},
        )

    try:
        sniffed = sniff_mime_type(prefix).strip().lower() if prefix else ""
    except Exception:
        sniffed = ""
    # O2: Uniform structural check. Run _is_docx_zip for every declared DOCX,
    # regardless of whether the sniffed MIME equals the declared MIME. Accept
    # only when the spooled zip carries word/document.xml and a
    # [Content_Types].xml declaring the wordprocessingml main part.
    if declared == _DOCX_MIME_TYPE:
        if not _is_docx_zip(spooled):
            raise _validation_failure(
                intent_id,
                "Uploaded file content does not match its declared type.",
                {
                    "content_type": (
                        "Declared content type does not match file contents."
                    )
                },
            )
    elif sniffed != declared:
        raise _validation_failure(
            intent_id,
            "Uploaded file content does not match its declared type.",
            {"content_type": ("Declared content type does not match file contents.")},
        )

    return {"size_bytes": size, "sha256": sha.hexdigest(), "mime_type": declared}


# Weights sum to exactly 100, so no division is ever performed and there is no
# division-by-zero risk. Each field contributes its weight only when filled.
# job_status is deliberately not scored: it carries a server default, so
# scoring it would inflate every profile regardless of user input.
_COMPLETION_WEIGHTS = {
    "headline": 15,
    "summary": 15,
    "city": 5,
    "country": 5,
    "experience_months": 10,
    "expected_salary_paise": 5,
    "category": 20,
    "skills": 10,
    "experience": 10,
    "education": 5,
}


def recompute_completion(employee_id):
    """Recompute and persist ``completion_percent`` for an employee profile.

    Each filled field contributes its configured weight; empty fields contribute
    zero. The score is capped at 100%. Idempotent and fast (simple reads plus a
    single targeted save), safe to invoke synchronously after any profile
    mutation.
    """
    try:
        profile = EmployeeProfile.objects.get(pk=employee_id)
    except EmployeeProfile.DoesNotExist:
        logger.warning("recompute_completion: profile %s does not exist", employee_id)
        return None

    score = 0
    if profile.headline:
        score += _COMPLETION_WEIGHTS["headline"]
    if profile.summary:
        score += _COMPLETION_WEIGHTS["summary"]
    if profile.city:
        score += _COMPLETION_WEIGHTS["city"]
    if profile.country:
        score += _COMPLETION_WEIGHTS["country"]
    if profile.experience_months is not None:
        score += _COMPLETION_WEIGHTS["experience_months"]
    if profile.expected_salary_paise is not None:
        score += _COMPLETION_WEIGHTS["expected_salary_paise"]
    if profile.category_id:
        score += _COMPLETION_WEIGHTS["category"]
    if profile.skills.exists():
        score += _COMPLETION_WEIGHTS["skills"]
    if profile.experiences.exists():
        score += _COMPLETION_WEIGHTS["experience"]
    if profile.educations.exists():
        score += _COMPLETION_WEIGHTS["education"]

    pct = min(100, score)
    profile.completion_percent = pct
    profile.save(update_fields=["completion_percent", "updated_at"])
    return pct
