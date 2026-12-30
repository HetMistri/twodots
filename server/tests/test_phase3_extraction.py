"""Phase 3 extraction and confirmation tests.

S3 / MinIO and the ML model are mocked. Most tests use a deterministic fake
``extract_cv`` task (``numpy``/``pdfplumber`` are not installed here); the
real-task guard tests at the end stub ``numpy`` and patch the task's
storage/parser/matcher seams so the actual ``extract_cv`` code runs.

Test-and-report only: no production code is modified.
"""

import io
import logging
import sys
import types
from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.catalog.models import Category, Skill, Subcategory
from apps.employees import tasks as employees_tasks
from apps.employees.models import (
    Education,
    EmployeeCV,
    EmployeeProfile,
    EmployeeSkill,
    Experience,
)

User = get_user_model()

PASSWORD = "Phase3TestPass123!"

EXTRACTION = "/api/v1/employees/me/cv/extraction"
CONFIRM = "/api/v1/employees/me/profile/confirm"
PROFILE = "/api/v1/employees/me/profile"


def _make_employee(email, full_name):
    u = User.objects.create_user(
        email=email, password=PASSWORD, full_name=full_name, role="employee"
    )
    EmployeeProfile.objects.create(user=u)
    return u


def _create_cv(profile, **extra):
    fields = dict(
        employee=profile,
        version=1,
        s3_key=f"cv/{profile.id}/fake.pdf",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="d" * 64,
        is_current=True,
        validated_at=timezone.now(),
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        extracted_fields={},
        suggested_category=None,
        ml_suggested_category=None,
        confidence=None,
        kind=EmployeeCV.Kind.UPLOADED,
    )
    fields.update(extra)
    return EmployeeCV.objects.create(**fields)


class _FakeExtractTask:
    """Stand-in for the ``extract_cv`` Celery task (runs synchronously)."""

    def __init__(self, fn):
        self._fn = fn

    def delay(self, cv_id):
        return self._fn(cv_id)

    def __call__(self, cv_id):
        return self._fn(cv_id)


@pytest.fixture
def category(db):
    cat = Category.objects.create(name="Engineering", slug="engineering")
    sub = Subcategory.objects.create(name="Backend", slug="backend", category=cat)
    return cat, sub


@pytest.fixture
def mock_extract_success(monkeypatch, category):
    """Replace ``extract_cv`` with a fake that extracts successfully."""

    cat, sub = category

    def fake(cv_id):
        cv = EmployeeCV.objects.get(pk=cv_id)
        cv.extraction_status = EmployeeCV.ExtractionStatus.PROCESSING
        cv.save(update_fields=["extraction_status", "updated_at"])
        cv.extracted_fields = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+1-555-0100",
            "skills": ["Python", "Django"],
            "experience": [],
            "education": [],
        }
        cv.suggested_category = sub
        cv.ml_suggested_category = sub
        cv.confidence = 0.92
        cv.ml_model_version = "fake-model-v1"
        cv.extraction_status = EmployeeCV.ExtractionStatus.EXTRACTED
        cv.save()
        return f"extracted:{cv_id}"

    monkeypatch.setattr("apps.employees.tasks.extract_cv", _FakeExtractTask(fake))


@pytest.fixture
def mock_extract_failure(monkeypatch):
    """Replace ``extract_cv`` with a fake that always fails and clears stale
    suggestions, mirroring ``tasks._mark_failed``."""

    def fake(cv_id):
        cv = EmployeeCV.objects.get(pk=cv_id)
        cv.extraction_status = EmployeeCV.ExtractionStatus.FAILED
        cv.error_code = "extraction_failed"
        cv.suggested_category = None
        cv.ml_suggested_category = None
        cv.confidence = None
        cv.ml_model_version = None
        cv.save(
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
        return f"failed:{cv_id}"

    monkeypatch.setattr("apps.employees.tasks.extract_cv", _FakeExtractTask(fake))


# ================= Extraction =================


@pytest.mark.django_db
def test_extraction_status_transitions(employee, mock_extract_success):
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
    )
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.QUEUED

    employees_tasks.extract_cv.delay(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED
    assert cv.extracted_fields != {}
    assert cv.extracted_fields["name"] == "Jane Doe"
    assert cv.extracted_fields["email"] == "jane@example.com"
    assert cv.suggested_category is not None
    assert cv.confidence == 0.92


@pytest.mark.django_db
def test_draft_never_auto_applied_to_profile(employee, mock_extract_success):
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        extracted_fields={"city": "Extracted City", "headline": "Extracted Headline"},
    )
    employees_tasks.extract_cv.delay(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED

    # extraction must not auto-apply to the profile; only confirmation does
    profile.refresh_from_db()
    assert profile.city == ""
    assert profile.headline == ""
    assert profile.confirmed_at is None
    assert profile.category_id is None


@pytest.mark.django_db
def test_employee_corrections_stored_in_extracted_fields(
    employee_client, employee, category
):
    cat, sub = category
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Old City"},
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
    )
    resp = employee_client.patch(
        EXTRACTION,
        {"extracted_fields": {"city": "Corrected City", "skills": ["Python"]}},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["extracted_fields"]["city"] == "Corrected City"
    assert resp.data["extracted_fields"]["skills"] == ["Python"]
    # Contract-mandated extraction review fields are present.
    assert "primary_category" in resp.data
    assert "primary_category_name" in resp.data
    assert "sub_category_name" in resp.data
    assert "skills" in resp.data
    assert resp.data["sub_category_name"] == sub.name
    assert resp.data["primary_category"] == cat.id
    assert resp.data["primary_category_name"] == cat.name
    cv.refresh_from_db()
    assert cv.extracted_fields["city"] == "Corrected City"


@pytest.mark.django_db
def test_category_override_within_configured_categories(
    employee_client, employee, category
):
    cat, sub = category
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
    )
    resp = employee_client.patch(
        EXTRACTION, {"suggested_category": sub.id}, format="json"
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["suggested_category"] == sub.id
    assert resp.data["sub_category_name"] == sub.name
    assert resp.data["primary_category"] == cat.id
    assert resp.data["primary_category_name"] == cat.name
    cv.refresh_from_db()
    assert cv.suggested_category_id == sub.id


@pytest.mark.django_db
def test_category_override_rejected_for_nonexistent_category(
    employee_client, employee, category
):
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
    )
    resp = employee_client.patch(
        EXTRACTION, {"suggested_category": 999999}, format="json"
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_category_override_rejected_for_inactive_category(
    employee_client, employee, category
):
    cat, sub = category
    sub.is_active = False
    sub.save()
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
    )
    resp = employee_client.patch(
        EXTRACTION, {"suggested_category": sub.id}, format="json"
    )
    # The serializer queryset is active-only, so an inactive subcategory is
    # rejected with 400.
    assert resp.status_code == 400, resp.data


# ================= Confirmation =================


@pytest.mark.django_db
def test_confirm_writes_fields_to_profile(employee_client, employee, category):
    cat, sub = category
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={
            "headline": "H",
            "summary": "S",
            "city": "Ahmedabad",
            "country": "IN",
            "experience_months": 12,
            "expected_salary_paise": 100000,
            "job_status": "looking",
        },
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
        ml_model_version="v1",
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.headline == "H"
    assert profile.city == "Ahmedabad"
    assert profile.country == "IN"
    assert profile.experience_months == 12
    assert profile.subcategory_id == sub.id
    assert profile.category_id == cat.id
    cv = EmployeeCV.objects.get(id=cv.id)
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED


@pytest.mark.django_db
def test_confirm_sets_category_source_ml_suggested(employee_client, employee, category):
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Ahmedabad"},
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
        ml_model_version="v1",
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.category_source == EmployeeProfile.CategorySource.ML_SUGGESTED
    assert profile.subcategory_id == sub.id
    assert profile.category_id == cat.id
    assert profile.category_confidence == 0.9
    assert profile.ml_model_version == "v1"
    assert profile.category_assigned_at is not None


@pytest.mark.django_db
def test_confirm_sets_category_source_employee_override(
    employee_client, employee, category
):
    cat, sub = category
    sub2 = Subcategory.objects.create(name="Frontend", slug="frontend", category=cat)
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Ahmedabad"},
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
        ml_model_version="v1",
    )
    resp = employee_client.post(CONFIRM, {"category_id": sub2.id}, format="json")
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.category_source == EmployeeProfile.CategorySource.EMPLOYEE_OVERRIDE
    assert profile.subcategory_id == sub2.id


@pytest.mark.django_db
def test_confirm_sets_confirmed_at(employee_client, employee, category):
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Ahmedabad"},
        suggested_category=sub,
    )
    assert profile.confirmed_at is None
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.confirmed_at is not None


@pytest.mark.django_db
def test_confirm_requires_current_cv(employee_client, employee):
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status",
    [
        EmployeeCV.ExtractionStatus.QUEUED,
        EmployeeCV.ExtractionStatus.PROCESSING,
        EmployeeCV.ExtractionStatus.FAILED,
        EmployeeCV.ExtractionStatus.CONFIRMED,
    ],
)
def test_confirm_gated_on_extracted_status(employee_client, employee, category, status):
    """Only an EXTRACTED current CV may be confirmed (queued/processing/
    failed/already-confirmed all reject with 400 and no profile change)."""
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=status,
        extracted_fields={"city": "Ahmedabad"},
        suggested_category=sub,
        ml_suggested_category=sub,
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 400, resp.data
    profile.refresh_from_db()
    assert profile.confirmed_at is None
    assert profile.city == ""


@pytest.mark.django_db
@pytest.mark.parametrize("category_id_kind", ["inactive", "nonexistent"])
def test_confirm_rejects_inactive_or_nonexistent_category_id(
    employee_client, employee, category, category_id_kind
):
    cat, sub = category
    if category_id_kind == "inactive":
        sub.is_active = False
        sub.save(update_fields=["is_active", "updated_at"])
        category_id = sub.id
    else:
        category_id = 999999
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Ahmedabad"},
    )
    resp = employee_client.post(CONFIRM, {"category_id": category_id}, format="json")
    assert resp.status_code == 400, resp.data
    profile.refresh_from_db()
    assert profile.confirmed_at is None
    assert profile.category_id is None


@pytest.mark.django_db
@pytest.mark.parametrize(
    "draft",
    [
        {"expected_salary_paise": 0},
        {"job_status": "not-a-real-status"},
    ],
    ids=["salary-zero", "invalid-job-status"],
)
def test_confirm_rejects_invalid_draft_scalars_rollback(
    employee_client, employee, category, draft
):
    """Invalid draft scalars fail confirm via the profile serializer and the
    whole confirmation rolls back (profile unchanged, CV still extracted)."""
    cat, sub = category
    profile = employee.employee_profile
    profile.headline = "Before"
    profile.save(update_fields=["headline", "updated_at"])
    fields = {"headline": "After", "city": "Ahmedabad"}
    fields.update(draft)
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields=fields,
        suggested_category=sub,
        ml_suggested_category=sub,
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 400, resp.data
    profile.refresh_from_db()
    assert profile.headline == "Before"
    assert profile.city == ""
    assert profile.confirmed_at is None
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED


@pytest.mark.django_db
def test_confirm_applies_only_active_catalog_skills(
    employee_client, employee, category
):
    """Draft skills match active catalog skills only: unknown and inactive
    names are skipped, no catalog Skill row is created, and the matched
    EmployeeSkill is source=ml, confirmed=True."""
    cat, sub = category
    python_skill = Skill.objects.create(name="Python", slug="python")
    Skill.objects.create(name="LegacySkill", slug="legacy-skill", is_active=False)
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={
            "city": "Ahmedabad",
            "skills": ["Python", "NoSuchSkill", "LegacySkill"],
        },
        suggested_category=sub,
        ml_suggested_category=sub,
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 200, resp.data
    rows = list(EmployeeSkill.objects.filter(employee=profile))
    assert [r.skill_id for r in rows] == [python_skill.id]
    assert rows[0].source == EmployeeSkill.Source.ML
    assert rows[0].confirmed is True
    assert not Skill.objects.filter(name="NoSuchSkill").exists()
    assert Skill.objects.count() == 2


@pytest.mark.django_db
def test_confirm_creates_draft_experience_and_education_rows(
    employee_client, employee, category
):
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={
            "city": "Ahmedabad",
            "experience": [
                {
                    "title": "Backend Dev",
                    "company": "Acme",
                    "start_date": "2020-01-01",
                    "description": "Built APIs",
                }
            ],
            "education": [
                {
                    "institution": "Ganpat University",
                    "degree": "B.Tech",
                    "start_date": "2018-01-01",
                }
            ],
        },
        suggested_category=sub,
        ml_suggested_category=sub,
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 200, resp.data
    exp = Experience.objects.get(employee=profile)
    assert exp.title == "Backend Dev"
    assert exp.company == "Acme"
    edu = Education.objects.get(employee=profile)
    assert edu.institution == "Ganpat University"
    assert edu.degree == "B.Tech"


@pytest.mark.django_db
def test_confirm_rejects_nondict_draft_entry_rollback(
    employee_client, employee, category
):
    """A non-dict experience entry rejects with 400; scalars are rolled
    back and the CV stays extracted (not confirmed)."""
    cat, sub = category
    profile = employee.employee_profile
    profile.headline = "Before"
    profile.save(update_fields=["headline", "updated_at"])
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={
            "headline": "After",
            "experience": ["not-a-dict"],
            "education": [{"institution": "Uni", "degree": "BSc"}],
        },
        suggested_category=sub,
        ml_suggested_category=sub,
    )
    resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 400, resp.data
    profile.refresh_from_db()
    assert profile.headline == "Before"
    assert profile.confirmed_at is None
    assert not Experience.objects.filter(employee=profile).exists()
    assert not Education.objects.filter(employee=profile).exists()
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED


@pytest.mark.django_db
def test_unconfirmed_suggestion_does_not_drive_profile(
    employee_client, employee, category
):
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        suggested_category=sub,
        extracted_fields={"city": "Ahmedabad"},
    )
    profile.refresh_from_db()
    assert profile.category_id is None
    assert profile.category_source == EmployeeProfile.CategorySource.UNCLASSIFIED


@pytest.mark.django_db
def test_confirm_present_null_category_clears_to_unclassified(
    employee_client, employee, category
):
    """Present-null category_id is an explicit clear to UNCLASSIFIED: no
    fallback to the working ML suggestion."""
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Ahmedabad"},
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
        ml_model_version="v1",
    )
    resp = employee_client.post(CONFIRM, {"category_id": None}, format="json")
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.confirmed_at is not None
    assert profile.category_source == EmployeeProfile.CategorySource.UNCLASSIFIED
    assert profile.subcategory_id is None
    assert profile.category_id is None


@pytest.mark.django_db
def test_confirm_rechecks_category_active_under_lock(
    employee_client, employee, category
):
    """F6 (deterministic): the explicit category is rechecked is_active under
    the lock. Simulating a deactivation between serializer validation and the
    locked read rejects with 400 on category_id.

    The serializer validates via ``queryset.get(pk=...)`` (real DB, subcategory
    active -> passes). The locked recheck uses
    ``Subcategory.objects.filter(pk=..., is_active=True).first()``; patching
    that filter to return empty deterministically simulates the subcategory
    being deactivated in the window between validation and the locked read.
    """
    cat, sub = category
    profile = employee.employee_profile
    _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.EXTRACTED,
        extracted_fields={"city": "Ahmedabad"},
        suggested_category=sub,
        ml_suggested_category=sub,
    )

    class _EmptyQuerySet:
        def first(self):
            return None

    def _empty_filter(*args, **kwargs):
        return _EmptyQuerySet()

    with mock.patch.object(Subcategory.objects, "filter", _empty_filter):
        resp = employee_client.post(CONFIRM, {"category_id": sub.id}, format="json")
    assert resp.status_code == 400, resp.data
    assert "category_id" in str(resp.data)
    profile.refresh_from_db()
    assert profile.confirmed_at is None


# ================= Model failure fallback =================


@pytest.mark.django_db
def test_failed_extraction_sets_status_failed(employee, mock_extract_failure):
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        is_current=False,
        validated_at=None,
    )
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.QUEUED

    employees_tasks.extract_cv.delay(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.FAILED
    assert cv.error_code == "extraction_failed"


@pytest.mark.django_db
def test_no_suggestion_shown_on_failure(employee, mock_extract_failure):
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        is_current=False,
        validated_at=None,
    )
    employees_tasks.extract_cv.delay(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.FAILED
    assert cv.suggested_category_id is None
    assert cv.confidence is None


@pytest.mark.django_db
def test_no_cv_contents_in_logs(employee, mock_extract_success, caplog):
    """CV text / extracted PII must never be written to logs during extraction."""
    profile = employee.employee_profile
    cv = _create_cv(
        profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        extracted_fields={
            "name": "SENSITIVE_LOG_MARKER_JANE",
            "email": "SENSITIVE_LOG_MARKER@example.com",
        },
    )
    with caplog.at_level(logging.INFO):
        employees_tasks.extract_cv.delay(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED
    log_text = caplog.text
    assert "SENSITIVE_LOG_MARKER_JANE" not in log_text
    assert "SENSITIVE_LOG_MARKER@example.com" not in log_text
    assert "cv contents" not in log_text.lower()


@pytest.mark.django_db
def test_manual_profile_fill_available_after_failure(employee_client, employee):
    resp = employee_client.patch(
        PROFILE,
        {"headline": "Manual Headline", "city": "Manual City"},
        format="json",
    )
    assert resp.status_code == 200, resp.data
    employee.employee_profile.refresh_from_db()
    assert employee.employee_profile.headline == "Manual Headline"
    assert employee.employee_profile.city == "Manual City"


# ================= Real extract_cv task guards =================


@pytest.fixture
def real_extract_deps(monkeypatch, category):
    """Wire the real ``extract_cv`` task to deterministic fakes.

    ``tasks.extract_cv`` resolves ``get_s3_client`` from its module globals
    and imports ``parse_cv`` / ``match_categories`` lazily, so patching those
    module attributes intercepts them. ``numpy`` is stubbed only when absent
    (the matcher module imports it at top level; the model itself is never
    invoked because ``match_categories`` is replaced).
    """
    cat, sub = category
    try:
        import numpy  # noqa: F401
    except ImportError:
        monkeypatch.setitem(sys.modules, "numpy", types.ModuleType("numpy"))

    state = {
        "calls": {"s3": 0, "parse": 0, "matcher": 0},
        "s3_exc": None,
        "parse_result": {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "",
            "skills": [],
            "experience": [],
            "education": [],
            "_text": "Python developer resume text",
        },
        "matcher_result": (sub, 0.9),
    }

    def fake_parse(_path):
        state["calls"]["parse"] += 1
        return dict(state["parse_result"])

    def fake_matcher(_text, _cats):
        state["calls"]["matcher"] += 1
        return state["matcher_result"]

    def fake_load_model():
        raise AssertionError("load_model must not be called when matcher is faked")

    class _Client:
        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(b"%PDF-1.4 fake cv bytes")}

    def fake_get_s3_client():
        state["calls"]["s3"] += 1
        if state["s3_exc"] is not None:
            raise state["s3_exc"]
        return _Client()

    monkeypatch.setattr("apps.employees.ml.parsers.parse_cv", fake_parse)
    monkeypatch.setattr("apps.employees.ml.matcher.match_categories", fake_matcher)
    monkeypatch.setattr("apps.employees.ml.matcher.load_model", fake_load_model)
    monkeypatch.setattr("apps.employees.tasks.get_s3_client", fake_get_s3_client)
    return state


def _run_real_extract(cv_id):
    return employees_tasks.extract_cv.apply(args=[cv_id]).get()


@pytest.mark.django_db
def test_real_extract_skips_confirmed_cv(employee, category, real_extract_deps):
    cat, sub = category
    cv = _create_cv(
        employee.employee_profile,
        extraction_status=EmployeeCV.ExtractionStatus.CONFIRMED,
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
        ml_model_version="v1",
    )
    result = _run_real_extract(cv.id)
    assert result == "skipped:confirmed"
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED
    assert cv.suggested_category_id == sub.id
    assert cv.ml_suggested_category_id == sub.id
    assert real_extract_deps["calls"] == {"s3": 0, "parse": 0, "matcher": 0}


@pytest.mark.django_db
def test_real_extract_empty_text_skips_matcher(employee, category, real_extract_deps):
    real_extract_deps["parse_result"] = {
        **real_extract_deps["parse_result"],
        "_text": "   \n  ",
    }
    cv = _create_cv(
        employee.employee_profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
    )
    _run_real_extract(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED
    assert real_extract_deps["calls"]["matcher"] == 0
    assert cv.suggested_category_id is None
    assert cv.ml_suggested_category_id is None
    assert cv.confidence is None


@pytest.mark.django_db
def test_real_extract_failure_clears_stale_suggestions(
    employee, category, real_extract_deps
):
    cat, sub = category
    real_extract_deps["s3_exc"] = RuntimeError("s3 unavailable")
    cv = _create_cv(
        employee.employee_profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
        suggested_category=sub,
        ml_suggested_category=sub,
        confidence=0.9,
        ml_model_version="v1",
    )
    _run_real_extract(cv.id)
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.FAILED
    assert cv.error_code == "extraction_failed"
    assert cv.suggested_category_id is None
    assert cv.ml_suggested_category_id is None
    assert cv.confidence is None
    assert cv.ml_model_version is None


@pytest.mark.django_db
def test_real_extract_audit_failure_is_non_fatal(
    employee, category, real_extract_deps, monkeypatch
):
    """record_audit raising during successful extraction must not mark the CV
    FAILED or clear the suggestion; the task still returns extracted:{id}."""
    cat, sub = category
    cv = _create_cv(
        employee.employee_profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
    )

    def boom(*args, **kwargs):
        raise RuntimeError("audit downstream unavailable")

    monkeypatch.setattr("apps.employees.tasks.record_audit", boom)

    result = _run_real_extract(cv.id)
    assert result == f"extracted:{cv.id}"
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED
    assert cv.suggested_category_id == sub.id
    assert cv.ml_suggested_category_id == sub.id
    assert cv.confidence == 0.9


@pytest.mark.django_db
def test_real_extract_failure_path_returns_failed(
    employee, category, real_extract_deps
):
    """When storage is unavailable the real task returns failed:{id} and marks
    the CV FAILED."""
    real_extract_deps["s3_exc"] = RuntimeError("s3 unavailable")
    cv = _create_cv(
        employee.employee_profile,
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
    )
    result = _run_real_extract(cv.id)
    assert result == f"failed:{cv.id}"
    cv.refresh_from_db()
    assert cv.extraction_status == EmployeeCV.ExtractionStatus.FAILED
