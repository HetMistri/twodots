import os

import magic
from django.core.exceptions import ValidationError

ALLOWED_CV_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_CV_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def validate_file_size(size_bytes: int, max_bytes: int):
    if size_bytes is None:
        raise ValidationError("File size is required.")
    if size_bytes <= 0:
        raise ValidationError("File is empty.")
    if max_bytes is None:
        raise ValidationError("max_bytes is required.")
    if size_bytes > max_bytes:
        raise ValidationError(f"File size exceeds limit of {max_bytes} bytes.")


def validate_cv_extension(filename: str):
    ext = os.path.splitext((filename or "").lower())[1]
    if ext not in ALLOWED_CV_EXTENSIONS:
        raise ValidationError("Only PDF and DOCX files are allowed.")
    return ext


def validate_cv_mime_type(mime_type: str):
    if (mime_type or "").lower() not in ALLOWED_CV_MIME_TYPES:
        raise ValidationError("Unsupported CV file type.")
    return mime_type.lower()


def sniff_mime_type(file_bytes: bytes) -> str:
    return magic.from_buffer(file_bytes[:4096], mime=True)
