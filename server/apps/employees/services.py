"""Employee CV / extraction services."""

import hashlib
import io
import os
import logging
import secrets
import uuid
import zipfile

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageOps

from apps.core.exceptions import ConflictError, PermissionDeniedError, ValidationError
from apps.core.models import PlatformSetting
from apps.core.storage import get_s3_client
from apps.core.validators import sniff_mime_type
from apps.discovery.models import Cart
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

    mime_type = sniffed if sniffed else declared
    if declared == _DOCX_MIME_TYPE:
        mime_type = declared
    return {"size_bytes": size, "sha256": sha.hexdigest(), "mime_type": mime_type}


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


# ---------------------------------------------------------------------------
# BR-CAT-008: price-change confirmation services
# ---------------------------------------------------------------------------

CONFIRMATION_TTL_SECONDS = int(
    os.environ.get("CONFIRMATION_TTL_SECONDS", "900")
)  # 15 minutes


def _require_cart_owner(cart, employer):
    """Defense-in-depth: ensure the actor owns the cart."""
    if cart is None or cart.employer_id != employer.id:
        raise PermissionDeniedError("cart_owner_only", code="cart_owner_only")


def create_price_confirmation(*, cart, employer, confirmed_price_paise):
    """Create a price confirmation bound to the cart.

    Called when checkout detects a price mismatch. Sets
    ``price_confirmation_required=True``, generates a single-use
    ``confirmation_token``, records the confirmed price and confirmation
    timestamp. Returns the confirmation token.

    Runs within the caller's transaction; no independent commit.
    """
    _require_cart_owner(cart, employer)
    cart.price_confirmation_required = True
    cart.confirmation_token = secrets.token_urlsafe(32)
    cart.confirmed_price_paise = int(confirmed_price_paise)
    cart.price_confirmed_at = timezone.now()
    cart.save(
        update_fields=[
            "price_confirmation_required",
            "confirmation_token",
            "confirmed_price_paise",
            "price_confirmed_at",
            "updated_at",
        ]
    )
    return cart.confirmation_token


def confirm_price_change(*, cart, employer, token):
    """Employer confirms a price change on their cart.

    Validates the token, refreshes ``price_confirmed_at``, clears
    ``price_confirmation_required`` (the employer has acknowledged the new
    price). The confirmation remains consumable until checkout consumes it.
    Idempotent: confirming twice returns the same result.

    Returns ``confirmed_price_paise``.
    """
    _require_cart_owner(cart, employer)
    with transaction.atomic():
        cart = Cart.objects.select_for_update().get(pk=cart.pk)
        if not cart.confirmation_token or cart.confirmation_token != token:
            raise ConflictError(
                "confirmation_token_invalid", code="confirmation_token_invalid"
            )
        if not cart.price_confirmed_at:
            raise ConflictError(
                "confirmation_not_confirmed", code="confirmation_not_confirmed"
            )
        elapsed = (timezone.now() - cart.price_confirmed_at).total_seconds()
        if elapsed > CONFIRMATION_TTL_SECONDS:
            raise ConflictError("confirmation_expired", code="confirmation_expired")
        # Idempotent replay: already confirmed, just refresh and return.
        cart.price_confirmed_at = timezone.now()
        cart.price_confirmation_required = False
        cart.save(
            update_fields=[
                "price_confirmed_at",
                "price_confirmation_required",
                "updated_at",
            ]
        )
        return cart.confirmed_price_paise


def consume_price_confirmation(*, cart, employer, token):
    """Checkout consumes a price confirmation (single-use).

    Validates the token and expiry, returns ``confirmed_price_paise``, then
    invalidates the confirmation so it cannot be reused. Raises on
    invalid/expired/missing confirmation.
    """
    _require_cart_owner(cart, employer)
    with transaction.atomic():
        cart = Cart.objects.select_for_update().get(pk=cart.pk)
        if not cart.price_confirmed_at or not cart.confirmation_token:
            raise ConflictError("confirmation_not_found", code="confirmation_not_found")
        if cart.confirmation_token != token:
            raise ConflictError(
                "confirmation_token_invalid", code="confirmation_token_invalid"
            )
        elapsed = (timezone.now() - cart.price_confirmed_at).total_seconds()
        if elapsed > CONFIRMATION_TTL_SECONDS:
            raise ConflictError("confirmation_expired", code="confirmation_expired")
        confirmed_price = cart.confirmed_price_paise
        # Single-use: invalidate after consumption.
        cart.price_confirmation_required = False
        cart.confirmation_token = None
        cart.price_confirmed_at = None
        cart.confirmed_price_paise = None
        cart.save(
            update_fields=[
                "price_confirmation_required",
                "confirmation_token",
                "price_confirmed_at",
                "confirmed_price_paise",
                "updated_at",
            ]
        )
        return confirmed_price


def invalidate_price_confirmation(*, cart, employer):
    """Invalidate any existing price confirmation on the cart.

    Called when a new price change is detected: the old confirmation is
    superseded and a fresh one must be obtained.
    """
    _require_cart_owner(cart, employer)
    with transaction.atomic():
        cart = Cart.objects.select_for_update().get(pk=cart.pk)
        cart.price_confirmation_required = False
        cart.confirmation_token = None
        cart.price_confirmed_at = None
        cart.confirmed_price_paise = None
        cart.save(
            update_fields=[
                "price_confirmation_required",
                "confirmation_token",
                "price_confirmed_at",
                "confirmed_price_paise",
                "updated_at",
            ]
        )


# ---------------------------------------------------------------------------
# Profile pictures (private storage + sanitized thumbnail)
# ---------------------------------------------------------------------------

_DEFAULT_PROFILE_PICTURE_MAX_SIZE_BYTES = 5 * 1024 * 1024
_PROFILE_PICTURE_MIME_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
_PROFILE_PICTURE_FORMAT_MIME_TYPES = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
_PROFILE_PICTURE_THUMBNAIL_SIZE = (320, 320)


def _profile_picture_max_size_bytes():
    raw = getattr(settings, "PROFILE_PICTURE_MAX_SIZE_BYTES", None)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = 0
    if value <= 0:
        return _DEFAULT_PROFILE_PICTURE_MAX_SIZE_BYTES
    return value


def _profile_picture_allowed_mime_types():
    raw = getattr(settings, "PROFILE_PICTURE_ALLOWED_MIME_TYPES", None)
    if isinstance(raw, str):
        raw = raw.split(",")
    allowed = set()
    if isinstance(raw, (list, tuple, set, frozenset)):
        for item in raw:
            if not isinstance(item, str):
                continue
            value = item.strip().lower()
            if value == "image/jpg":
                value = "image/jpeg"
            if value in _PROFILE_PICTURE_MIME_EXTENSIONS:
                allowed.add(value)
    return allowed or set(_PROFILE_PICTURE_MIME_EXTENSIONS)


def _read_profile_picture_bytes(uploaded_file):
    max_bytes = _profile_picture_max_size_bytes()
    declared_size = getattr(uploaded_file, "size", None)
    if isinstance(declared_size, int):
        if declared_size <= 0:
            raise ValidationError(
                "Image file is empty.", fields={"file": "Image file is empty."}
            )
        if declared_size > max_bytes:
            raise ValidationError(
                "Image file too large.",
                fields={"file": "Exceeds maximum allowed size."},
            )
    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    try:
        data = uploaded_file.read(max_bytes + 1)
    except Exception:
        raise ValidationError(
            "Image file could not be read.",
            fields={"file": "Image file could not be read."},
        ) from None
    if isinstance(data, str):
        data = data.encode()
    if not data:
        raise ValidationError(
            "Image file is empty.", fields={"file": "Image file is empty."}
        )
    if len(data) > max_bytes:
        raise ValidationError(
            "Image file too large.", fields={"file": "Exceeds maximum allowed size."}
        )
    return data


def _flatten_profile_picture_to_rgb(image):
    if "A" in image.getbands():
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, (0, 0), mask=image.getchannel("A"))
        return background
    return image.convert("RGB")


def _strip_profile_picture_metadata(image, mime_type):
    if mime_type == "image/jpeg":
        base = image.convert("RGB")
    elif "A" in image.getbands() or "transparency" in image.info:
        base = image.convert("RGBA")
    else:
        base = image.convert("RGB")
    # Rebuild from raw pixels so EXIF/IPTC/XMP/comment metadata is dropped.
    return Image.frombytes(base.mode, base.size, base.tobytes())


def sanitize_profile_picture(uploaded_file):
    """Validate and sanitize an uploaded profile picture.

    Returns the sanitized original bytes (metadata stripped, EXIF transposed),
    a 320x320 center-cropped JPEG thumbnail, and stored-byte metadata. Raises
    ``ValidationError`` (400) for unsupported, corrupt, oversized, or
    decompression-bomb inputs.
    """
    data = _read_profile_picture_bytes(uploaded_file)
    try:
        sniffed = (sniff_mime_type(data[:4096]) or "").strip().lower()
    except Exception:
        sniffed = ""
    if sniffed == "image/jpg":
        sniffed = "image/jpeg"
    allowed = _profile_picture_allowed_mime_types()
    if not sniffed or sniffed not in allowed:
        raise ValidationError(
            "Unsupported image type.", fields={"file": "Unsupported image type."}
        )

    try:
        with Image.open(io.BytesIO(data)) as probe:
            probe.verify()
    except Exception:
        raise ValidationError(
            "Invalid image file.", fields={"file": "Invalid or corrupt image file."}
        ) from None

    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            fmt = (image.format or "").upper()
            mime_type = _PROFILE_PICTURE_FORMAT_MIME_TYPES.get(fmt)
            max_pixels = getattr(Image, "MAX_IMAGE_PIXELS", None)
            if max_pixels is not None and image.width * image.height > max_pixels:
                raise ValidationError(
                    "Image dimensions are too large.",
                    fields={"file": "Image dimensions are too large."},
                )
            if mime_type is None or mime_type not in allowed or mime_type != sniffed:
                raise ValidationError(
                    "Unsupported image type.",
                    fields={"file": "Unsupported image type."},
                )
            transposed = ImageOps.exif_transpose(image)
            cleaned = _strip_profile_picture_metadata(transposed, mime_type)
    except ValidationError:
        raise
    except Image.DecompressionBombError:
        raise ValidationError(
            "Image dimensions are too large.",
            fields={"file": "Image dimensions are too large."},
        ) from None
    except Exception:
        raise ValidationError(
            "Invalid image file.", fields={"file": "Invalid or corrupt image file."}
        ) from None

    original_buffer = io.BytesIO()
    if mime_type == "image/jpeg":
        cleaned.save(original_buffer, format="JPEG", quality=90, optimize=True)
    elif mime_type == "image/png":
        cleaned.save(original_buffer, format="PNG", optimize=True)
    else:
        cleaned.save(original_buffer, format="WEBP", quality=90)
    original_bytes = original_buffer.getvalue()

    thumb_source = _flatten_profile_picture_to_rgb(cleaned)
    thumbnail = ImageOps.fit(
        thumb_source,
        _PROFILE_PICTURE_THUMBNAIL_SIZE,
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5),
    )
    thumbnail_buffer = io.BytesIO()
    thumbnail.save(thumbnail_buffer, format="JPEG", quality=85)
    thumbnail_bytes = thumbnail_buffer.getvalue()

    return {
        "mime_type": mime_type,
        "extension": _PROFILE_PICTURE_MIME_EXTENSIONS[mime_type],
        "original_bytes": original_bytes,
        "thumbnail_bytes": thumbnail_bytes,
        "sha256": hashlib.sha256(original_bytes).hexdigest(),
        "size_bytes": len(original_bytes),
    }


def _delete_s3_keys_best_effort(keys, profile_id):
    keys = [key for key in keys if key]
    if not keys:
        return
    bucket = getattr(settings, "MINIO_BUCKET", "twodots") or "twodots"
    try:
        client = get_s3_client()
    except Exception:
        logger.warning(
            "profile picture: S3 client unavailable for profile %s", profile_id
        )
        return
    for key in keys:
        try:
            client.delete_object(Bucket=bucket, Key=key)
        except Exception:
            logger.warning(
                "profile picture: S3 delete failed for profile %s", profile_id
            )


def store_profile_picture(profile, uploaded_file):
    """Sanitize, upload, and persist a profile picture and thumbnail.

    Old objects are deleted best-effort only after the DB update succeeds.
    """
    sanitized = sanitize_profile_picture(uploaded_file)
    original_key = (
        f"profile-pictures/{profile.id}/{uuid.uuid4()}.{sanitized['extension']}"
    )
    thumbnail_key = f"profile-pictures/{profile.id}/thumbnails/{uuid.uuid4()}.jpg"
    bucket = getattr(settings, "MINIO_BUCKET", "twodots") or "twodots"
    client = get_s3_client()
    uploaded_keys = []
    try:
        client.put_object(
            Bucket=bucket,
            Key=original_key,
            Body=sanitized["original_bytes"],
            ContentType=sanitized["mime_type"],
        )
        uploaded_keys.append(original_key)
        client.put_object(
            Bucket=bucket,
            Key=thumbnail_key,
            Body=sanitized["thumbnail_bytes"],
            ContentType="image/jpeg",
        )
        uploaded_keys.append(thumbnail_key)
    except Exception:
        for key in uploaded_keys:
            try:
                client.delete_object(Bucket=bucket, Key=key)
            except Exception:
                pass
        logger.warning("profile picture: upload failed for profile %s", profile.id)
        raise

    old_keys = [profile.profile_picture_key, profile.profile_picture_thumbnail_key]
    updated_at = timezone.now()
    profile.profile_picture_key = original_key
    profile.profile_picture_thumbnail_key = thumbnail_key
    profile.profile_picture_mime_type = sanitized["mime_type"]
    profile.profile_picture_size_bytes = sanitized["size_bytes"]
    profile.profile_picture_sha256 = sanitized["sha256"]
    profile.profile_picture_updated_at = updated_at
    profile.save(
        update_fields=[
            "profile_picture_key",
            "profile_picture_thumbnail_key",
            "profile_picture_mime_type",
            "profile_picture_size_bytes",
            "profile_picture_sha256",
            "profile_picture_updated_at",
            "updated_at",
        ]
    )
    _delete_s3_keys_best_effort(old_keys, profile.id)
    return sanitized


def clear_profile_picture(profile):
    """Clear the profile picture fields and best-effort delete stored objects.

    Returns True when a picture was present and cleared, False otherwise.
    """
    old_keys = [profile.profile_picture_key, profile.profile_picture_thumbnail_key]
    had_picture = bool(
        old_keys[0]
        or old_keys[1]
        or profile.profile_picture_mime_type
        or profile.profile_picture_sha256
        or profile.profile_picture_updated_at is not None
        or profile.profile_picture_size_bytes is not None
    )
    if not had_picture:
        return False
    profile.profile_picture_key = ""
    profile.profile_picture_thumbnail_key = ""
    profile.profile_picture_mime_type = ""
    profile.profile_picture_size_bytes = None
    profile.profile_picture_sha256 = ""
    profile.profile_picture_updated_at = None
    profile.save(
        update_fields=[
            "profile_picture_key",
            "profile_picture_thumbnail_key",
            "profile_picture_mime_type",
            "profile_picture_size_bytes",
            "profile_picture_sha256",
            "profile_picture_updated_at",
            "updated_at",
        ]
    )
    _delete_s3_keys_best_effort(old_keys, profile.id)
    return True


# ---------------------------------------------------------------------------
# Generated CV regeneration triggers
# ---------------------------------------------------------------------------


def request_profile_cv_regeneration(profile_id, *, reason="profile_updated"):
    """Bump profile_version and schedule generated CV regeneration.

    Returns the new profile_version, or None when the profile is missing or
    not confirmed. The Celery task is queued on transaction commit; scheduling
    failures are logged (ids only) and never raised into the caller.
    """
    try:
        profile = EmployeeProfile.objects.get(pk=profile_id)
    except EmployeeProfile.DoesNotExist:
        return None
    if profile.confirmed_at is None:
        return None

    version = None
    with transaction.atomic():
        try:
            locked = EmployeeProfile.objects.select_for_update().get(pk=profile_id)
        except EmployeeProfile.DoesNotExist:
            return None
        if locked.confirmed_at is None:
            return None
        locked.profile_version = (locked.profile_version or 0) + 1
        locked.save(update_fields=["profile_version", "updated_at"])
        version = locked.profile_version

        def _schedule(profile_id=profile_id, version=version, reason=reason):
            try:
                from apps.employees.tasks import generate_profile_cv

                generate_profile_cv.delay(profile_id, version)
            except Exception:
                logger.warning(
                    "request_profile_cv_regeneration: scheduling failed for profile %s "
                    "version %s reason %s",
                    profile_id,
                    version,
                    reason,
                )

        transaction.on_commit(_schedule)
    return version
