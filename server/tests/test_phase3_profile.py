"""Phase 3 employee profile lifecycle tests — profile, experience, education,
visibility, dashboard and completion.

Test-and-report only: these tests never modify production code. They exercise
the employee profile API surface and the completion task deterministically.
No S3 or ML services are involved here.
"""

from unittest import mock

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.catalog.models import Category, Skill, Subcategory
from apps.employees.models import (
    Education,
    EmployeeCV,
    EmployeeProfile,
    Experience,
)
from apps.employees.tasks import recompute_completion

User = get_user_model()

PASSWORD = "Phase3TestPass123!"

PROFILE = "/api/v1/employees/me/profile"
EXPERIENCE_LIST = "/api/v1/employees/me/experience"
EDUCATION_LIST = "/api/v1/employees/me/education"
VISIBILITY = "/api/v1/employees/me/visibility"
DASHBOARD = "/api/v1/employees/me/dashboard"
CONFIRM = "/api/v1/employees/me/profile/confirm"


def _make_employee(email, full_name, **kwargs):
    u = User.objects.create_user(
        email=email, password=PASSWORD, full_name=full_name, role="employee", **kwargs
    )
    EmployeeProfile.objects.create(user=u)
    return u


def _create_cv(profile, **extra):
    from django.utils import timezone as _tz

    fields = dict(
        employee=profile,
        version=1,
        s3_key=f"cv/{profile.id}/fake.pdf",
        original_filename="cv.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="d" * 64,
        is_current=True,
        validated_at=_tz.now(),
        extraction_status=EmployeeCV.ExtractionStatus.QUEUED,
    )
    fields.update(extra)
    return EmployeeCV.objects.create(**fields)


# ================= Profile CRUD =================


@pytest.mark.django_db
def test_profile_auto_created_on_registration(api):
    resp = api.post(
        "/api/v1/auth/register/employee",
        {
            "full_name": "Registered Employee",
            "email": "regemp@test.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
            "accept_terms": True,
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    user = User.objects.get(email="regemp@test.com")
    assert EmployeeProfile.objects.filter(
        user=user
    ).exists(), "registration must auto-create an EmployeeProfile"


@pytest.mark.django_db
def test_profile_get_own(employee_client, employee):
    profile = employee.employee_profile
    resp = employee_client.get(PROFILE)
    assert resp.status_code == 200, resp.data
    assert resp.data["id"] == profile.id
    assert resp.data["headline"] == profile.headline
    assert "city" in resp.data
    assert "country" in resp.data
    assert "visibility" in resp.data
    assert "completion_percent" in resp.data


@pytest.mark.django_db
def test_profile_patch_fields(employee_client, employee):
    resp = employee_client.patch(
        PROFILE,
        {
            "headline": "Senior Backend Engineer",
            "summary": "Experienced Django engineer",
            "city": "Ahmedabad",
            "country": "IN",
            "job_status": "open_to_better",
            "experience_months": 24,
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    assert resp.data["headline"] == "Senior Backend Engineer"
    assert resp.data["city"] == "Ahmedabad"
    assert resp.data["country"] == "IN"
    assert resp.data["job_status"] == "open_to_better"
    assert resp.data["experience_months"] == 24
    employee.employee_profile.refresh_from_db()
    assert employee.employee_profile.headline == "Senior Backend Engineer"


@pytest.mark.django_db
def test_profile_patch_ignores_readonly_fields(employee_client, employee):
    profile = employee.employee_profile
    resp = employee_client.patch(
        PROFILE,
        {
            "category_source": "admin_override",
            "completion_percent": 99,
            "confirmed_at": "2020-01-01T00:00:00Z",
            "category": 999999,
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.category_source != "admin_override"
    assert profile.completion_percent == 0
    assert profile.confirmed_at is None
    assert profile.category_id is None


@pytest.mark.django_db
def test_profile_non_employee_denied(employer_client, employer):
    resp = employer_client.get(PROFILE)
    assert resp.status_code in (401, 403), resp.data


@pytest.mark.django_db
def test_profile_unauthenticated_denied(api):
    resp = api.get(PROFILE)
    assert resp.status_code == 401


@pytest.mark.django_db
def test_profile_get_missing_profile_returns_404():
    """An employee-role user with no EmployeeProfile row gets 404, not 500."""
    from rest_framework.test import APIClient

    user = User.objects.create_user(
        email="no-profile@test.com",
        password=PASSWORD,
        full_name="No Profile",
        role="employee",
    )
    assert not EmployeeProfile.objects.filter(user=user).exists()
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get(PROFILE)
    assert resp.status_code == 404, resp.data


@pytest.mark.django_db
def test_profile_patch_rejects_zero_salary(employee_client, employee):
    resp = employee_client.patch(PROFILE, {"expected_salary_paise": 0}, format="json")
    assert resp.status_code == 400, resp.data
    assert "expected_salary_paise" in str(resp.data)
    employee.employee_profile.refresh_from_db()
    assert employee.employee_profile.expected_salary_paise is None


@pytest.mark.django_db
def test_profile_scoped_to_owner(employee_client, employee):
    # another employee's data must not leak through me/profile
    other = User.objects.create_user(
        email="other-profile@test.com",
        password=PASSWORD,
        full_name="Other",
        role="employee",
    )
    EmployeeProfile.objects.create(
        user=other, headline="Other Headline", city="Other City"
    )
    resp = employee_client.get(PROFILE)
    assert resp.status_code == 200
    assert resp.data["id"] == employee.employee_profile.id
    assert resp.data["headline"] != "Other Headline"
    assert resp.data["city"] != "Other City"


# ================= Experience CRUD =================


@pytest.mark.django_db
def test_experience_create_list_patch_delete(employee_client, employee):
    create = employee_client.post(
        EXPERIENCE_LIST,
        {
            "title": "Software Engineer",
            "company": "Acme Corp",
            "start_date": "2020-01-01",
            "end_date": "2022-01-01",
            "is_current": False,
            "description": "Built things.",
        },
        format="json",
    )
    assert create.status_code == 201, create.data
    exp_id = create.data["id"]
    assert create.data["title"] == "Software Engineer"

    list_resp = employee_client.get(EXPERIENCE_LIST)
    assert list_resp.status_code == 200
    assert any(e["id"] == exp_id for e in list_resp.data)

    patch = employee_client.patch(
        f"{EXPERIENCE_LIST}/{exp_id}",
        {"title": "Senior Software Engineer"},
        format="json",
    )
    assert patch.status_code == 200, patch.data
    assert patch.data["title"] == "Senior Software Engineer"

    delete = employee_client.delete(f"{EXPERIENCE_LIST}/{exp_id}")
    assert delete.status_code == 204, delete.data

    list_resp = employee_client.get(EXPERIENCE_LIST)
    assert not any(e["id"] == exp_id for e in list_resp.data)


@pytest.mark.django_db
def test_experience_create_requires_start_date(employee_client, employee):
    resp = employee_client.post(
        EXPERIENCE_LIST, {"title": "Dev", "company": "Co"}, format="json"
    )
    assert resp.status_code == 400, resp.data


@pytest.mark.django_db
def test_experience_owner_only_enforcement(employee_client, employee):
    other = User.objects.create_user(
        email="other-exp@test.com",
        password=PASSWORD,
        full_name="OtherExp",
        role="employee",
    )
    other_profile = EmployeeProfile.objects.create(user=other)
    exp = Experience.objects.create(
        employee=other_profile,
        title="Other Job",
        company="Other Co",
        start_date="2020-01-01",
    )
    # endpoints are scoped to the caller's own profile → other's experience
    # is not reachable (404, not 200)
    resp = employee_client.get(f"{EXPERIENCE_LIST}/{exp.id}")
    assert resp.status_code == 404, resp.data
    patch = employee_client.patch(
        f"{EXPERIENCE_LIST}/{exp.id}", {"title": "Hacked"}, format="json"
    )
    assert patch.status_code == 404, patch.data
    delete = employee_client.delete(f"{EXPERIENCE_LIST}/{exp.id}")
    assert delete.status_code == 404, delete.data


# ================= Education CRUD =================


@pytest.mark.django_db
def test_education_create_list_patch_delete(employee_client, employee):
    create = employee_client.post(
        EDUCATION_LIST,
        {
            "institution": "Ganpat University",
            "degree": "B.Tech",
            "field_of_study": "Computer Science",
            "start_date": "2018-01-01",
            "end_date": "2022-01-01",
            "grade": "A",
        },
        format="json",
    )
    assert create.status_code == 201, create.data
    edu_id = create.data["id"]

    list_resp = employee_client.get(EDUCATION_LIST)
    assert list_resp.status_code == 200
    assert any(e["id"] == edu_id for e in list_resp.data)

    patch = employee_client.patch(
        f"{EDUCATION_LIST}/{edu_id}", {"grade": "A+"}, format="json"
    )
    assert patch.status_code == 200, patch.data
    assert patch.data["grade"] == "A+"

    delete = employee_client.delete(f"{EDUCATION_LIST}/{edu_id}")
    assert delete.status_code == 204, delete.data


@pytest.mark.django_db
def test_education_owner_only_enforcement(employee_client, employee):
    other = User.objects.create_user(
        email="other-edu@test.com",
        password=PASSWORD,
        full_name="OtherEdu",
        role="employee",
    )
    other_profile = EmployeeProfile.objects.create(user=other)
    edu = Education.objects.create(
        employee=other_profile,
        institution="Other Uni",
        degree="BSc",
        start_date="2018-01-01",
    )
    resp = employee_client.get(f"{EDUCATION_LIST}/{edu.id}")
    assert resp.status_code == 404, resp.data


# ================= Visibility =================


@pytest.mark.django_db
def test_visibility_toggle(employee_client, employee):
    resp = employee_client.patch(VISIBILITY, {"visibility": "private"}, format="json")
    assert resp.status_code == 200, resp.data
    assert resp.data["visibility"] == "private"
    employee.employee_profile.refresh_from_db()
    assert employee.employee_profile.visibility == "private"

    resp = employee_client.patch(VISIBILITY, {"visibility": "public"}, format="json")
    assert resp.status_code == 200, resp.data
    assert resp.data["visibility"] == "public"


@pytest.mark.django_db
def test_visibility_rejects_invalid_value(employee_client, employee):
    resp = employee_client.patch(VISIBILITY, {"visibility": "everyone"}, format="json")
    assert resp.status_code == 400, resp.data


# ================= Dashboard / Completion =================


@pytest.mark.django_db
def test_dashboard_returns_completion_status_next_step(employee_client, employee):
    resp = employee_client.get(DASHBOARD)
    assert resp.status_code == 200, resp.data
    assert "completion_percent" in resp.data
    assert "profile_status" in resp.data
    assert "next_step" in resp.data
    assert resp.data["profile_status"] == "draft"
    assert resp.data["next_step"] == "confirm_profile"
    assert resp.data["generated_cv_status"] == "none"
    assert resp.data["generated_cv_version"] is None
    assert resp.data["profile_version"] == employee.employee_profile.profile_version


@pytest.mark.django_db
def test_dashboard_confirmed_status(employee_client, employee):
    profile = employee.employee_profile
    profile.confirmed_at = timezone.now()
    profile.save(update_fields=["confirmed_at", "updated_at"])
    resp = employee_client.get(DASHBOARD)
    assert resp.status_code == 200, resp.data
    assert resp.data["profile_status"] == "confirmed"
    # Confirmed but no READY generated CV for the current profile_version ->
    # cv_generating, not "complete".
    assert resp.data["next_step"] == "cv_generating"
    assert resp.data["generated_cv_status"] == "none"
    assert resp.data["generated_cv_version"] is None
    assert resp.data["profile_version"] == profile.profile_version


@pytest.mark.django_db
def test_dashboard_confirmed_complete_when_ready_generated_cv_matches_version(
    employee_client, employee
):
    """Confirmed + a current READY GENERATED CV whose profile_version matches
    the profile -> next_step == "complete"."""
    profile = employee.employee_profile
    profile.confirmed_at = timezone.now()
    profile.profile_version = 3
    profile.save(update_fields=["confirmed_at", "profile_version", "updated_at"])
    EmployeeCV.objects.create(
        employee=profile,
        version=5,
        s3_key=f"cv/{profile.id}/generated.pdf",
        original_filename="generated.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="d" * 64,
        is_current=True,
        validated_at=timezone.now(),
        extraction_status=EmployeeCV.ExtractionStatus.NOT_APPLICABLE,
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.READY,
        template_name="default",
        template_version="1",
        generated_at=timezone.now(),
        profile_version=profile.profile_version,
    )
    resp = employee_client.get(DASHBOARD)
    assert resp.status_code == 200, resp.data
    assert resp.data["profile_status"] == "confirmed"
    assert resp.data["next_step"] == "complete"
    assert resp.data["generated_cv_status"] == "ready"
    assert resp.data["generated_cv_version"] == 5
    assert resp.data["profile_version"] == profile.profile_version


@pytest.mark.django_db
def test_dashboard_confirmed_cv_failed_when_latest_generation_failed(
    employee_client, employee
):
    """Confirmed + latest generation for current version FAILED and no READY
    for the current version -> next_step == "cv_failed"."""
    profile = employee.employee_profile
    profile.confirmed_at = timezone.now()
    profile.profile_version = 2
    profile.save(update_fields=["confirmed_at", "profile_version", "updated_at"])
    EmployeeCV.objects.create(
        employee=profile,
        version=4,
        s3_key=f"cv/{profile.id}/generated-failed.pdf",
        original_filename="generated.pdf",
        mime_type="application/pdf",
        size_bytes=1000,
        sha256="d" * 64,
        is_current=False,
        validated_at=None,
        extraction_status=EmployeeCV.ExtractionStatus.NOT_APPLICABLE,
        kind=EmployeeCV.Kind.GENERATED,
        generation_status=EmployeeCV.GenerationStatus.FAILED,
        template_name="default",
        template_version="1",
        profile_version=profile.profile_version,
    )
    resp = employee_client.get(DASHBOARD)
    assert resp.status_code == 200, resp.data
    assert resp.data["profile_status"] == "confirmed"
    assert resp.data["next_step"] == "cv_failed"
    assert resp.data["generated_cv_status"] == "failed"
    assert resp.data["generated_cv_version"] is None
    assert resp.data["profile_version"] == profile.profile_version


@pytest.mark.django_db
def test_completion_percent_updates_via_recompute(employee_client, employee):
    profile = employee.employee_profile
    employee_client.patch(
        PROFILE,
        {"headline": "H", "summary": "S", "city": "Ahmedabad", "experience_months": 12},
        format="json",
    )
    cat = Category.objects.create(name="Engineering", slug="engineering")
    Subcategory.objects.create(name="Backend", slug="backend", category=cat)
    skill = Skill.objects.create(name="Python", slug="python")
    profile.skills.add(skill)
    Experience.objects.create(
        employee=profile, title="Dev", company="Co", start_date="2020-01-01"
    )
    Education.objects.create(employee=profile, institution="Uni", degree="BSc")

    # recompute_completion is a Celery task; run it eagerly so the stored
    # completion_percent reflects the populated fields.
    recompute_completion.delay(profile.id)
    profile.refresh_from_db()
    assert (
        profile.completion_percent > 0
    ), "completion_percent should reflect populated fields"

    resp = employee_client.get(DASHBOARD)
    assert resp.status_code == 200
    assert resp.data["completion_percent"] == profile.completion_percent


@pytest.mark.django_db
def test_completion_percent_zero_for_empty_profile(employee_client, employee):
    resp = employee_client.get(DASHBOARD)
    assert resp.status_code == 200, resp.data
    assert resp.data["completion_percent"] == 0


@pytest.mark.django_db
def test_completion_exact_weights_job_status_unscored(employee, employee_client):
    """Exact completion weights: job_status carries a server default and is
    unscored; headline alone contributes exactly 15."""
    profile = employee.employee_profile
    assert profile.job_status == EmployeeProfile.JobStatus.LOOKING
    recompute_completion.delay(profile.id)
    profile.refresh_from_db()
    assert profile.completion_percent == 0

    profile.headline = "Only Headline"
    profile.save(update_fields=["headline", "updated_at"])
    recompute_completion.delay(profile.id)
    profile.refresh_from_db()
    assert profile.completion_percent == 15


@pytest.mark.django_db
def test_confirm_still_200_when_recompute_completion_raises(employee_client, employee):
    """Post-commit hardening: recompute_completion raising during profile
    confirm must not 500 the response. The confirm is already committed, so the
    profile is confirmed (confirmed_at set) and a 200 is still returned."""
    cat = Category.objects.create(name="Engineering", slug="engineering")
    sub = Subcategory.objects.create(name="Backend", slug="backend", category=cat)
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
    assert profile.confirmed_at is None
    with mock.patch(
        "apps.employees.views.recompute_completion", side_effect=RuntimeError("boom")
    ):
        resp = employee_client.post(CONFIRM, {}, format="json")
    assert resp.status_code == 200, resp.data
    profile.refresh_from_db()
    assert profile.confirmed_at is not None
    assert profile.subcategory_id == sub.id
    assert profile.category_id == cat.id
