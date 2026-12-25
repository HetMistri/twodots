import os

import magic
from django.core.exceptions import ValidationError

ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_CV_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

# Extension -> MIME map for the CV types defined today. Extensions allowed
# by configuration but absent here contribute no permitted MIME type: strict
# mapping in ``_permitted_cv_mime_types`` applies, with no legacy fallback.
CV_EXTENSION_MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _normalize_cv_extensions(allowed):
    """Normalize bare/dotted extensions to a deduped set of ``.ext`` strings."""
    normalized = set()
    for item in allowed or []:
        if not isinstance(item, str):
            continue
        value = item.strip().lower()
        if not value:
            continue
        if not value.startswith("."):
            value = "." + value
        normalized.add(value)
    return normalized


def _resolve_allowed_cv_extensions(allowed=None):
    """Resolve allowed CV extensions: explicit param > PlatformSetting > defaults.

    The ``PlatformSetting`` singleton (pk=1) stores bare extensions such as
    ``["pdf", "docx"]``; they are normalized to ``.pdf``/``.docx`` form.
    A missing row or any DB error (unavailable DB, missing table, access
    outside a django-db test, ...) falls back to the hardcoded defaults so
    validation never crashes solely because the setting cannot be read.
    """
    if allowed is not None:
        return _normalize_cv_extensions(allowed)
    try:
        from apps.core.models import PlatformSetting

        setting = PlatformSetting.objects.filter(pk=1).first()
        if setting is None:
            return set(ALLOWED_CV_EXTENSIONS)
        resolved = _normalize_cv_extensions(setting.allowed_cv_types)
        return resolved or set(ALLOWED_CV_EXTENSIONS)
    except Exception:  # pragma: no cover - DB unavailable must not crash validation
        return set(ALLOWED_CV_EXTENSIONS)


def _permitted_cv_mime_types(allowed_extensions):
    """Return MIME types permitted for the resolved allowed extensions.

    Strict mapping: only extensions with an entry in
    ``CV_EXTENSION_MIME_TYPES`` contribute a permitted MIME type. An allowed
    extension with no known MIME mapping contributes nothing (no legacy
    fallback). Adding a supported CV type therefore requires adding its
    extension->MIME mapping to ``CV_EXTENSION_MIME_TYPES``.
    """
    permitted = set()
    for ext in allowed_extensions:
        mime = CV_EXTENSION_MIME_TYPES.get(ext)
        if mime is not None:
            permitted.add(mime)
    return permitted


def validate_file_size(size_bytes: int, max_bytes: int):
    if size_bytes is None:
        raise ValidationError("File size is required.")
    if size_bytes <= 0:
        raise ValidationError("File is empty.")
    if max_bytes is None:
        raise ValidationError("max_bytes is required.")
    if size_bytes > max_bytes:
        raise ValidationError(f"File size exceeds limit of {max_bytes} bytes.")


def validate_cv_extension(filename: str, allowed=None):
    """Validate a CV filename extension against the resolved allowed set.

    ``allowed`` (optional) is an iterable of bare (``"pdf"``) or dotted
    (``".pdf"``) extensions; when omitted the ``PlatformSetting`` singleton
    is consulted, falling back to ``{".pdf", ".docx"}`` (see
    ``_resolve_allowed_cv_extensions``).
    """
    ext = os.path.splitext((filename or "").lower())[1]
    if ext not in _resolve_allowed_cv_extensions(allowed):
        raise ValidationError("Only PDF and DOCX files are allowed.")
    return ext


def validate_cv_mime_type(mime_type: str, allowed=None):
    """Validate a CV MIME type against the resolved allowed extensions.

    ``allowed`` works as in ``validate_cv_extension``; only MIME types
    mapped from the resolved extensions are permitted (strict mapping, no
    legacy fallback for unmapped extensions).
    """
    normalized = (mime_type or "").lower()
    if normalized not in _permitted_cv_mime_types(
        _resolve_allowed_cv_extensions(allowed)
    ):
        raise ValidationError("Unsupported CV file type.")
    return normalized


def sniff_mime_type(file_bytes: bytes) -> str:
    return magic.from_buffer(file_bytes[:4096], mime=True)
