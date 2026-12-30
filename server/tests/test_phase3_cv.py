"""Phase 3 CV upload lifecycle tests — upload intent, confirm, versioning,
is_current, privacy, cross-employee denial.

S3 / MinIO is mocked (no real object store required). Confirm-upload now
performs real storage validation via
``apps.employees.services.validate_uploaded_object`` (HEAD / size / SHA-256 /
sniffed MIME == declared MIME) before the atomic locked CV create; the fake
S3 client below supplies that stored-object behaviour deterministically.
"""

import hashlib
import io
import zipfile

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.employees.models import EmployeeCV, EmployeeProfile

User = get_user_model()

PASSWORD = "Phase3TestPass123!"

UPLOAD_INTENT = "/api/v1/employees/me/cv/upload-intent"
CONFIRM_UPLOAD = "/api/v1/employees/me/cv/confirm-upload"
CV_LIST = "/api/v1/employees/me/cv"

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n%%EOF\n"


class _FakeS3Client:
    """Deterministic stand-in for the boto3 client used by services."""

    def __init__(self, body=PDF_BYTES, content_length=None, head_exc=None):
        self._body = body
        self._content_length = len(body) if content_length is None else content_length
        self._head_exc = head_exc

    def head_object(self, Bucket, Key):
        if self._head_exc is not None:
            raise self._head_exc
        return {"ContentLength": self._content_length}

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self._body)}


class _FakeExtractTask:
    """Stand-in for the ``extract_cv`` Celery task (records ``delay`` calls)."""

    def __init__(self, fn):
        self._fn = fn

    def delay(self, cv_id):
        return self._fn(cv_id)

    def __call__(self, cv_id):
        return self._fn(cv_id)


@pytest.fixture
def mock_s3(monkeypatch):
    """Install a fake S3 client on ``apps.employees.services``.

    Returns a callable ``install(client, sniff=None)``; ``sniff`` optionally
    replaces ``apps.employees.services.sniff_mime_type`` for determinism.
    """

    def _install(client, sniff=None):
        monkeypatch.setattr("apps.employees.services.get_s3_client", lambda: client)
        if sniff is not None:
            monkeypatch.setattr(
                "apps.employees.services.sniff_mime_type", lambda _b: sniff
            )

    return _install


@pytest.fixture
def mock_extract_delay(monkeypatch):
    """Record ``extract_cv.delay`` calls (views imports it lazily on_commit)."""
    calls = []
    monkeypatch.setattr(
        "apps.employees.tasks.extract_cv", _FakeExtractTask(calls.append)
    )
    return calls


def _make_intent(employee_client, filename="cv.pdf", content_type=PDF_MIME, size=1000):
    resp = employee_client.post(
        UPLOAD_INTENT,
        {"filename": filename, "content_type": content_type, "size_bytes": size},
        format="json",
    )
    assert resp.status_code == 201, resp.data
    return resp.data["intent_id"]


@pytest.fixture
def platform_setting(db):
    from apps.core.models import PlatformSetting

    setting, _ = PlatformSetting.objects.get_or_create(
        pk=1,
        defaults={
            "allowed_cv_types": ["pdf", "docx"],
            "cv_max_size_bytes": 10 * 1024 * 1024,
            "ticket_attachment_max_size_bytes": 10 * 1024 * 1024,
            "support_email": "support@twodots.test",
            "ticket_attachments_enabled": True,
            "ticket_sla_note": "",
        },
    )
    return setting


@pytest.fixture
def mock_presigned_upload(monkeypatch):
    """Mock presigned upload URL generation so no real S3/MinIO is needed."""

    def fake(key, content_type, expires_in=3600, max_bytes=None):
        return {
            "url": "http://minio.example/presigned",
            "fields": {"Content-Type": content_type},
            "key": key,
        }

    monkeypatch.setattr("apps.employees.views.generate_presigned_upload_url", fake)
    return fake


def _make_employee(email, full_name):
    u = User.objects.create_user(
        email=email, password=PASSWORD, full_name=full_name, role="employee"
    )
    EmployeeProfile.objects.create(user=u)
    return u


def _create_cv(
    profile, version=1, is_current=True, extraction_status="queued", **extra
):
    fields = dict(
        employee=profile,
        version=version,
        s3_key=f"cv/{profile.id}/fake/key.pdf",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="d" * 64,
        is_current=is_current,
        extraction_status=extraction_status,
    )
    # is_current=True requires validated_at to be non-null (DB check
    # constraint ``employees_employeecv_current_requires_validated``).
    if is_current:
        fields.setdefault("validated_at", timezone.now())
    fields.update(extra)
    return EmployeeCV.objects.create(**fields)


# ================= Upload Intent =================


@pytest.mark.django_db
def test_upload_intent_valid(employee_client, employee, mock_presigned_upload):
    resp = employee_client.post(
        UPLOAD_INTENT,
        {"filename": "cv.pdf", "content_type": "application/pdf", "size_bytes": 1000},
        format="json",
    )
    assert resp.status_code == 201, resp.data
    assert "intent_id" in resp.data
    assert "url" in resp.data
    assert "fields" in resp.data
    cached = cache.get(f"cv_intent:{resp.data['intent_id']}")
    assert cached is not None
    assert cached["filename"] == "cv.pdf"
    assert cached["employee_id"] == employee.employee_profile.id


@pytest.mark.django_db
def test_upload_intent_returns_presigned_fields(
    employee_client, employee, mock_presigned_upload
):
    resp = employee_client.post(
        UPLOAD_INTENT,
        {
            "filename": "cv.docx",
            "content_type": (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
            "size_bytes": 500,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.data
    assert resp.data["url"] == "http://minio.example/presigned"


@pytest.mark.django_db
def test_upload_intent_rejects_wrong_type(employee_client, employee):
    resp = employee_client.post(
        UPLOAD_INTENT,
        {
            "filename": "cv.exe",
            "content_type": "application/x-msdownload",
            "size_bytes": 1000,
        },
        format="json",
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_upload_intent_rejects_oversized(employee_client, employee):
    resp = employee_client.post(
        UPLOAD_INTENT,
        {
            "filename": "cv.pdf",
            "content_type": "application/pdf",
            # 10 MB is the approved OQ-014 CV limit, so the oversized case
            # must be strictly above it (10 MB + 1 byte).
            "size_bytes": 10 * 1024 * 1024 + 1,
        },
        format="json",
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_upload_intent_rejects_missing_fields(employee_client, employee):
    resp = employee_client.post(UPLOAD_INTENT, {}, format="json")
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_upload_intent_rejects_extension_mime_mismatch(
    employee_client, employee, mock_presigned_upload
):
    # Strict ext<->MIME pairing: .pdf filename with the DOCX MIME is rejected.
    resp = employee_client.post(
        UPLOAD_INTENT,
        {"filename": "cv.pdf", "content_type": DOCX_MIME, "size_bytes": 1000},
        format="json",
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_upload_intent_sanitizes_path_filename(
    employee_client, employee, mock_presigned_upload
):
    intent_id = _make_intent(employee_client, filename="a/b/cv.pdf")
    cached = cache.get(f"cv_intent:{intent_id}")
    assert cached is not None
    assert cached["filename"] == "cv.pdf"
    assert cached["key"].endswith("/cv.pdf")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "filename",
    ["cv\x01.pdf", "a" * 252 + ".pdf"],
    ids=["control-char", "over-255-chars"],
)
def test_upload_intent_rejects_invalid_filename(employee_client, employee, filename):
    resp = employee_client.post(
        UPLOAD_INTENT,
        {"filename": filename, "content_type": PDF_MIME, "size_bytes": 1000},
        format="json",
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_upload_intent_rejects_quote_in_filename(
    employee_client, employee, mock_presigned_upload
):
    """A double-quote in the filename is rejected (hardened chars)."""
    resp = employee_client.post(
        UPLOAD_INTENT,
        {"filename": 'cv"name.pdf', "content_type": PDF_MIME, "size_bytes": 1000},
        format="json",
    )
    assert resp.status_code == 400, resp.data
    assert "filename" in str(resp.data)


@pytest.mark.django_db
def test_upload_intent_rejects_semicolon_in_filename(
    employee_client, employee, mock_presigned_upload
):
    """A semicolon in the filename is rejected (hardened chars)."""
    resp = employee_client.post(
        UPLOAD_INTENT,
        {"filename": "cv;name.pdf", "content_type": PDF_MIME, "size_bytes": 1000},
        format="json",
    )
    assert resp.status_code == 400, resp.data
    assert "filename" in str(resp.data)


# ================= Confirm Upload =================


@pytest.mark.django_db
def test_confirm_upload_rejects_invalid_intent(employee_client, employee):
    resp = employee_client.post(
        CONFIRM_UPLOAD, {"intent_id": "does-not-exist"}, format="json"
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_confirm_upload_rejects_missing_intent_id(employee_client, employee):
    resp = employee_client.post(CONFIRM_UPLOAD, {}, format="json")
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_confirm_upload_belongs_to_owner(
    employee_client, employee, mock_presigned_upload
):
    other = _make_employee("cv-other@test.com", "Other CV")
    other_client = APIClient()
    other_client.force_authenticate(user=other)
    intent = employee_client.post(
        UPLOAD_INTENT,
        {"filename": "cv.pdf", "content_type": "application/pdf", "size_bytes": 1000},
        format="json",
    )
    assert intent.status_code == 201, intent.data
    resp = other_client.post(
        CONFIRM_UPLOAD, {"intent_id": intent.data["intent_id"]}, format="json"
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db(transaction=True)
def test_confirm_upload_creates_cv_record(
    employee_client,
    employee,
    platform_setting,
    mock_presigned_upload,
    mock_s3,
    mock_extract_delay,
):
    """Confirm-upload validates the stored object, then creates CV v1.

    Storage values come from the real object: HEAD size, SHA-256 of the
    streamed body, and sniffed MIME == declared MIME. The extraction task
    is enqueued via ``transaction.on_commit`` after the atomic create.
    """
    mock_s3(_FakeS3Client(content_length=1000), sniff=PDF_MIME)
    intent_id = _make_intent(employee_client)
    resp = employee_client.post(CONFIRM_UPLOAD, {"intent_id": intent_id}, format="json")
    assert resp.status_code == 201, resp.data
    assert resp.data["version"] == 1
    assert resp.data["is_current"] is True
    assert resp.data["mime_type"] == PDF_MIME
    assert resp.data["size_bytes"] == 1000
    cv = EmployeeCV.objects.get(pk=resp.data["id"])
    assert cv.sha256 == hashlib.sha256(PDF_BYTES).hexdigest()
    assert cv.size_bytes == 1000
    assert cv.mime_type == PDF_MIME
    assert cv.validated_at is not None
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.QUEUED
    assert cache.get(f"cv_intent:{intent_id}") is None
    assert mock_extract_delay == [cv.id]


@pytest.mark.django_db(transaction=True)
def test_confirm_upload_sets_validated_at(
    employee_client,
    employee,
    platform_setting,
    mock_presigned_upload,
    mock_s3,
    mock_extract_delay,
):
    """Confirm-upload must stamp validated_at on the new current CV."""
    mock_s3(_FakeS3Client(content_length=1000), sniff=PDF_MIME)
    intent_id = _make_intent(employee_client)
    resp = employee_client.post(CONFIRM_UPLOAD, {"intent_id": intent_id}, format="json")
    assert resp.status_code == 201, resp.data
    cv = EmployeeCV.objects.get(pk=resp.data["id"])
    assert cv.is_current is True
    assert cv.validated_at is not None
    assert cv.sha256 == hashlib.sha256(PDF_BYTES).hexdigest()
    assert cache.get(f"cv_intent:{intent_id}") is None
    assert mock_extract_delay == [cv.id]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "case",
    ["head-raises", "oversize", "sniff-mismatch"],
    ids=["head-raises", "oversize", "sniff-mismatch"],
)
def test_confirm_upload_storage_failure_no_new_cv(
    employee_client, employee, platform_setting, mock_presigned_upload, mock_s3, case
):
    """Storage validation failures reject with 400 and create no CV row.

    The previous current CV must remain current and untouched.
    """
    profile = employee.employee_profile
    previous = _create_cv(profile, version=1, is_current=True)
    if case == "head-raises":
        mock_s3(_FakeS3Client(head_exc=RuntimeError("NoSuchKey")))
    elif case == "oversize":
        mock_s3(
            _FakeS3Client(content_length=platform_setting.cv_max_size_bytes + 1),
            sniff=PDF_MIME,
        )
    else:
        mock_s3(_FakeS3Client(content_length=1000), sniff="text/plain")

    intent_id = _make_intent(employee_client)
    resp = employee_client.post(CONFIRM_UPLOAD, {"intent_id": intent_id}, format="json")
    assert resp.status_code == 400, resp.data
    assert EmployeeCV.objects.filter(employee=profile).count() == 1
    previous.refresh_from_db()
    assert previous.is_current is True


def _build_docx_zip(
    *,
    with_word_document=True,
    with_content_types=True,
    content_type_override=None,
):
    """Build a >4096-byte DOCX zip (ZIP_STORED) with deterministic filler.

    Includes ``docProps/thumbnail.bin`` (~8 KiB of ``bytes(range(256))*32``) so
    the body exceeds the 4 KiB sniff prefix, forcing the DOCX spool branch.
    """
    filler = bytes(range(256)) * 32  # 8192 deterministic bytes
    declared_ct = content_type_override or (
        "application/vnd.openxmlformats-officedocument."
        "wordprocessingml.document.main+xml"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        if with_content_types:
            zf.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
                'content-types">'
                f'<Override PartName="/word/document.xml" ContentType="{declared_ct}"/>'
                "</Types>",
            )
        if with_word_document:
            zf.writestr(
                "word/document.xml",
                '<?xml version="1.0"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                'wordprocessingml/2006/main"><w:body/></w:document>',
            )
        zf.writestr("docProps/thumbnail.bin", filler)
    return buf.getvalue()


@pytest.mark.django_db(transaction=True)
def test_confirm_upload_docx_zip_branch_accepted(
    employee_client,
    employee,
    platform_setting,
    mock_presigned_upload,
    mock_s3,
    mock_extract_delay,
):
    """Declared DOCX sniffing as application/zip is accepted only when the
    spooled zip carries word/document.xml plus a [Content_Types].xml declaring
    the wordprocessingml main part. Storage values come from the real object."""
    body = _build_docx_zip()
    mock_s3(_FakeS3Client(body=body, content_length=len(body)), sniff="application/zip")
    intent_id = _make_intent(
        employee_client,
        filename="cv.docx",
        content_type=DOCX_MIME,
        size=len(body),
    )
    resp = employee_client.post(CONFIRM_UPLOAD, {"intent_id": intent_id}, format="json")
    assert resp.status_code == 201, resp.data
    assert resp.data["mime_type"] == DOCX_MIME
    cv = EmployeeCV.objects.get(pk=resp.data["id"])
    assert cv.mime_type == DOCX_MIME
    assert cv.size_bytes == len(body)
    assert cv.sha256 == hashlib.sha256(body).hexdigest()
    assert cache.get(f"cv_intent:{intent_id}") is None
    assert mock_extract_delay == [cv.id]


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize(
    "variant",
    [
        "no_word_document",
        "spreadsheet_types",
        "no_content_types",
    ],
    ids=[
        "plain-zip-without-word",
        "word-document-spreadsheet-content-types",
        "word-document-no-content-types",
    ],
)
def test_confirm_upload_docx_zip_branch_rejected(
    employee_client,
    employee,
    platform_setting,
    mock_presigned_upload,
    mock_s3,
    variant,
):
    """A declared DOCX sniffing as application/zip is rejected (400, no CV row)
    when the zip lacks the required DOCX parts."""
    body = _build_docx_zip(
        with_word_document=variant != "no_word_document",
        with_content_types=variant != "no_content_types",
        content_type_override=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
            if variant == "spreadsheet_types"
            else None
        ),
    )
    mock_s3(_FakeS3Client(body=body, content_length=len(body)), sniff="application/zip")
    profile = employee.employee_profile
    previous = _create_cv(profile, version=1, is_current=True)
    intent_id = _make_intent(
        employee_client,
        filename="cv.docx",
        content_type=DOCX_MIME,
        size=len(body),
    )
    resp = employee_client.post(CONFIRM_UPLOAD, {"intent_id": intent_id}, format="json")
    assert resp.status_code == 400, resp.data
    assert EmployeeCV.objects.filter(employee=profile).count() == 1
    previous.refresh_from_db()
    assert previous.is_current is True


# ================= Version monotonic & is_current (via ORM) =================


@pytest.mark.django_db
def test_version_monotonic(employee_client, employee):
    versions = []
    for i in range(3):
        cv = _create_cv(employee.employee_profile, version=i + 1, is_current=False)
        versions.append(cv.version)
    assert versions == [1, 2, 3], versions

    list_resp = employee_client.get(CV_LIST)
    assert list_resp.status_code == 200
    assert [c["version"] for c in list_resp.data] == [3, 2, 1]


@pytest.mark.django_db
def test_is_current_swap_only_one_current(employee_client, employee):
    profile = employee.employee_profile
    # Per-kind uniqueness: one current UPLOADED and one current GENERATED may
    # coexist, but only one current CV per kind.
    _create_cv(
        profile,
        version=1,
        is_current=True,
        original_filename="cv1.pdf",
        kind=EmployeeCV.Kind.UPLOADED,
    )
    cv2 = _create_cv(
        profile,
        version=2,
        is_current=False,
        original_filename="cv2.pdf",
        kind=EmployeeCV.Kind.UPLOADED,
    )

    # Simulate the confirm-upload swap: unset previous current, set new current.
    profile.cvs.filter(kind=EmployeeCV.Kind.UPLOADED, is_current=True).update(
        is_current=False
    )
    cv2.is_current = True
    cv2.validated_at = timezone.now()
    cv2.save()

    list_resp = employee_client.get(CV_LIST)
    assert list_resp.status_code == 200
    current_uploaded = [
        cv
        for cv in list_resp.data
        if cv["is_current"] and cv["kind"] == EmployeeCV.Kind.UPLOADED
    ]
    assert len(current_uploaded) == 1
    assert current_uploaded[0]["version"] == 2
    assert current_uploaded[0]["id"] == cv2.id


@pytest.mark.django_db
def test_is_current_one_current_per_kind_can_coexist(employee_client, employee):
    profile = employee.employee_profile
    # A current UPLOADED CV and a current READY GENERATED CV can be current at
    # the same time (partial unique constraint is per (employee, kind)).
    uploaded = _create_cv(
        profile,
        version=1,
        is_current=True,
        original_filename="uploaded.pdf",
        kind=EmployeeCV.Kind.UPLOADED,
        extraction_status=EmployeeCV.ExtractionStatus.CONFIRMED,
    )
    generated = _create_cv(
        profile,
        version=2,
        is_current=True,
        original_filename="generated.pdf",
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.READY,
        validated_at=timezone.now(),
    )

    list_resp = employee_client.get(CV_LIST)
    assert list_resp.status_code == 200
    current = [cv for cv in list_resp.data if cv["is_current"]]
    assert len(current) == 2
    kinds = {cv["kind"] for cv in current}
    assert kinds == {EmployeeCV.Kind.UPLOADED, EmployeeCV.Kind.GENERATED}
    assert {cv["version"] for cv in current} == {uploaded.version, generated.version}


# ================= Privacy / cross-employee =================


@pytest.mark.django_db
def test_cv_list_cross_employee_denial():
    u1 = _make_employee("cv-a@test.com", "CVA")
    u2 = _make_employee("cv-b@test.com", "CVB")
    p1 = u1.employee_profile
    _create_cv(p1, version=1, original_filename="private.pdf")

    client1 = APIClient()
    client1.force_authenticate(user=u1)
    resp = client1.get(CV_LIST)
    assert resp.status_code == 200
    assert len(resp.data) == 1
    assert resp.data[0]["original_filename"] == "private.pdf"

    client2 = APIClient()
    client2.force_authenticate(user=u2)
    resp = client2.get(CV_LIST)
    assert resp.status_code == 200
    assert resp.data == []


@pytest.mark.django_db
def test_cv_preview_excludes_protected_fields(employee, employee_client):
    profile = employee.employee_profile
    _create_cv(
        profile,
        version=1,
        s3_key="super-secret-s3-key",
        extracted_fields={"name": "Secret Person", "email": "secret@x.com"},
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
    )
    resp = employee_client.get(CV_LIST)
    assert resp.status_code == 200, resp.data
    row = resp.data[0]
    # EmployeeCVSerializer exposes only these read-only fields; s3_key,
    # extracted_fields and sha256 are never exposed.
    assert set(row) <= {
        "id",
        "version",
        "original_filename",
        "mime_type",
        "size_bytes",
        "is_current",
        "extraction_status",
        "uploaded_at",
        "kind",
        "generation_status",
        "template_name",
        "template_version",
        "generated_at",
        "profile_version",
        "source_deleted_at",
        "error_code",
    }
    assert "s3_key" not in row
    assert "extracted_fields" not in row
    assert "sha256" not in row


# ================= Sniff smoke (libmagic vs declared DOCX/PDF MIME) =================


def _minimal_docx_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
            'content-types"><Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.'
            'wordprocessingml.document.main+xml"/></Types>',
        )
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/'
            'wordprocessingml/2006/main"><w:body/></w:document>',
        )
    return buf.getvalue()


def test_sniff_mime_type_recognises_pdf_and_docx():
    """libmagic must sniff PDF and real DOCX bytes to their declared MIMEs.

    Confirm-upload requires sniffed == declared exactly, so a DOCX sniffed
    as ``application/zip`` would reject every legitimate DOCX upload.
    """
    from apps.core.validators import sniff_mime_type

    assert sniff_mime_type(PDF_BYTES) == PDF_MIME
    assert sniff_mime_type(_minimal_docx_bytes()) == DOCX_MIME
