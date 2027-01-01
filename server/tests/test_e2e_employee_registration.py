"""End-to-end employee registration + CV upload workflow test.

Runs the complete flow against the in-memory test database with a mocked
(in-memory) S3 client and eager Celery tasks. No production code or
migrations are modified. The ML model (sentence-transformers) is loaded
for real so extraction genuinely runs.

Random resume selection: a fixed seed (42) is used for reproducibility.
"""

import io
import os
import random
import time
import uuid
from pathlib import Path

import numpy as np
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.catalog.models import Category, Skill, Subcategory
from apps.core.models import PlatformSetting
from apps.employees.ml.matcher import load_model as load_ml_model
from apps.employees.models import EmployeeCV, EmployeeProfile

User = get_user_model()

PASSWORD = "E2ERegTestPass123!"
DATA_ROOT = Path(__file__).resolve().parents[2] / "docs/test/data/data"


def _fixture_corpus_available() -> bool:
    """Return True only when the repo-local CV corpus (and at least one PDF) exists."""
    if not DATA_ROOT.is_dir():
        return False
    return any(
        path.is_file() and path.suffix.lower() == ".pdf"
        for path in DATA_ROOT.rglob("*")
    )


def _is_writable_dir(path: str) -> bool:
    try:
        os.makedirs(path, exist_ok=True)
        return os.access(path, os.W_OK)
    except OSError:
        return False


@pytest.fixture(autouse=True)
def _writable_model_cache(tmp_path, monkeypatch):
    """Use the configured model cache when writable; otherwise a temp dir.

    Some local .env files point at the Docker-only path
    (/app/.cache/huggingface), which is not writable on a host where /app does
    not exist. Keep tests independent of that path; the manual cache-dir check
    still verifies the configured path is honored.
    """
    configured = getattr(settings, "ML_MODEL_CACHE_DIR", "") or ""
    if configured and _is_writable_dir(configured):
        return
    target = tmp_path / "hf-cache"
    target.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "ML_MODEL_CACHE_DIR", str(target))


UPLOAD_INTENT = "/api/v1/employees/me/cv/upload-intent"
CONFIRM_UPLOAD = "/api/v1/employees/me/cv/confirm-upload"
PROFILE_CONFIRM = "/api/v1/employees/me/profile/confirm"
DASHBOARD = "/api/v1/employees/me/dashboard"
CV_DOWNLOAD = "/api/v1/employees/me/cv/{cv_id}/download"

# ---------------------------------------------------------------------------
# Fake S3 client (in-memory, no network)
# ---------------------------------------------------------------------------


class _FakeS3Client:
    def __init__(self):
        self._objects = {}

    def generate_presigned_post(
        self, Bucket, Key, Fields=None, Conditions=None, ExpiresIn=3600
    ):
        return {"url": f"http://fake-s3/{Bucket}/{Key}", "fields": Fields or {}}

    def head_object(self, Bucket, Key):
        if Key not in self._objects:
            raise Exception("NoSuchKey")
        return {"ContentLength": len(self._objects[Key])}

    def get_object(self, Bucket, Key):
        if Key not in self._objects:
            raise Exception("NoSuchKey")
        return {"Body": io.BytesIO(self._objects[Key])}

    def put_object(self, Bucket, Key, Body, ContentType=None):
        if hasattr(Body, "read"):
            Body = Body.read()
        if isinstance(Body, str):
            Body = Body.encode()
        self._objects[Key] = Body
        return {"ETag": "fake-etag"}

    def delete_object(self, Bucket, Key):
        self._objects.pop(Key, None)
        return {}

    def generate_presigned_url(self, operation, Params, ExpiresIn=3600):
        return f"http://fake-s3/presigned/{Params.get('Key')}"


@pytest.fixture
def fake_s3(monkeypatch):
    client = _FakeS3Client()
    monkeypatch.setattr(
        "apps.core.storage.get_s3_client", lambda endpoint_url=None: client
    )
    monkeypatch.setattr("apps.employees.services.get_s3_client", lambda: client)
    monkeypatch.setattr("apps.employees.tasks.get_s3_client", lambda: client)
    return client


def test_ml_model_loads():
    """Smoke-test real model loading and inference without fixture CVs."""
    model = load_ml_model()
    embedding = model.encode(["hello world"], normalize_embeddings=True)
    assert embedding.shape == (1, 384)
    assert np.isfinite(embedding).all()


@pytest.mark.django_db(transaction=True)
def test_e2e_employee_registration_full_flow(fake_s3, monkeypatch):
    if not _fixture_corpus_available():
        pytest.skip("CV fixture corpus absent/untracked; CI uses the model smoke test")

    timings = {}
    steps = []

    def record(name, passed, detail):
        steps.append((name, passed, detail))
        print(f"\n[STEP] {name}: {'PASS' if passed else 'FAIL'} — {detail}")

    # ---- Step 0: warm ML model (timed, separate from flow) ----
    t0 = time.perf_counter()
    try:
        load_ml_model()
        warmup = time.perf_counter() - t0
        timings["model_warmup"] = warmup
        record(
            "Model warmup", True, f"{warmup:.2f}s (sentence-transformers load/download)"
        )
    except Exception as exc:
        warmup = time.perf_counter() - t0
        timings["model_warmup"] = warmup
        record("Model warmup", False, f"{warmup:.2f}s — {type(exc).__name__}: {exc}")
        raise

    # ---- Step 1: register real employee user ----
    t0 = time.perf_counter()
    try:
        email = f"e2e-{uuid.uuid4().hex[:8]}@twodots.test"
        user = User.objects.create_user(
            email=email, password=PASSWORD, full_name="E2E Employee", role="employee"
        )
        profile = EmployeeProfile.objects.create(user=user)
        timings["registration"] = time.perf_counter() - t0
        record(
            "User registration",
            True,
            f"email={email}, user_id={user.id}, role={user.role}, profile_id={profile.id}",
        )
    except Exception as exc:
        timings["registration"] = time.perf_counter() - t0
        record("User registration", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Step 2: pick random resume PDF ----
    t0 = time.perf_counter()
    try:
        rng = random.Random(42)
        all_pdfs = []
        for dirpath, _dirs, files in os.walk(DATA_ROOT):
            for f in files:
                if f.lower().endswith(".pdf"):
                    all_pdfs.append(os.path.join(dirpath, f))
        assert all_pdfs, "No PDF resumes found"
        chosen = rng.choice(all_pdfs)
        source_category = os.path.basename(os.path.dirname(chosen))
        size_bytes = os.path.getsize(chosen)
        with open(chosen, "rb") as fh:
            resume_bytes = fh.read()
        timings["cv_selection"] = time.perf_counter() - t0
        record(
            "Random CV selection",
            True,
            f"path={chosen}, category={source_category}, size={size_bytes} bytes",
        )
    except Exception as exc:
        timings["cv_selection"] = time.perf_counter() - t0
        record("Random CV selection", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Setup: catalog data + platform setting ----
    cat = Category.objects.create(name="Engineering", slug="engineering")
    Subcategory.objects.create(
        name="Software Developer", slug="software-developer", category=cat
    )
    Subcategory.objects.create(
        name="Data Scientist", slug="data-scientist", category=cat
    )
    Subcategory.objects.create(name="IT Support", slug="it-support", category=cat)
    Skill.objects.create(name="Python", slug="python")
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

    api = APIClient()
    api.force_authenticate(user=user)

    filename = os.path.basename(chosen)
    content_type = "application/pdf"

    # ---- Step 3: CV upload (intent + put object + confirm) ----
    t0 = time.perf_counter()
    try:
        # upload intent
        resp = api.post(
            UPLOAD_INTENT,
            {
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
            },
            format="json",
        )
        assert (
            resp.status_code == 201
        ), f"upload-intent failed: {resp.status_code} {resp.data}"
        intent_id = resp.data["intent_id"]
        cached = cache.get(f"cv_intent:{intent_id}")
        assert cached is not None, "intent not cached"
        key = cached["key"]
        # simulate client PUT into S3
        fake_s3._objects[key] = resume_bytes

        # confirm upload
        resp2 = api.post(CONFIRM_UPLOAD, {"intent_id": intent_id}, format="json")
        assert (
            resp2.status_code == 201
        ), f"confirm-upload failed: {resp2.status_code} {resp2.data}"
        cv_id = resp2.data["id"]
        assert (
            resp2.data["kind"] == "uploaded"
        ), f"kind != uploaded: {resp2.data.get('kind')}"
        uploaded_cv = EmployeeCV.objects.get(pk=cv_id)
        assert uploaded_cv.kind == EmployeeCV.Kind.UPLOADED
        timings["cv_upload"] = time.perf_counter() - t0
        record(
            "CV upload",
            True,
            f"intent_id={intent_id}, cv_id={cv_id}, kind=uploaded, version={uploaded_cv.version}",
        )
    except Exception as exc:
        timings["cv_upload"] = time.perf_counter() - t0
        record("CV upload", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Step 4: extraction (already ran eagerly during confirm-upload) ----
    t0 = time.perf_counter()
    try:
        uploaded_cv.refresh_from_db()
        assert (
            uploaded_cv.extraction_status == EmployeeCV.ExtractionStatus.EXTRACTED
        ), f"extraction_status={uploaded_cv.extraction_status}"
        assert uploaded_cv.suggested_category is not None, "suggested_category is None"
        assert uploaded_cv.confidence is not None, "confidence is None"
        fields = uploaded_cv.extracted_fields or {}
        skills = fields.get("skills") or []
        experience = fields.get("experience") or []
        education = fields.get("education") or []
        timings["extraction"] = time.perf_counter() - t0
        record(
            "Extraction",
            True,
            f"suggested_category={uploaded_cv.suggested_category_id} ({uploaded_cv.suggested_category.name}), "
            f"confidence={uploaded_cv.confidence:.4f}, skills={len(skills)}, "
            f"experience={len(experience)}, education={len(education)}",
        )
    except Exception as exc:
        timings["extraction"] = time.perf_counter() - t0
        record("Extraction", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Step 5: profile confirmation ----
    t0 = time.perf_counter()
    try:
        # confirm using the working suggestion (no category_id supplied)
        resp = api.post(PROFILE_CONFIRM, {}, format="json")
        assert (
            resp.status_code == 201 or resp.status_code == 200
        ), f"profile-confirm failed: {resp.status_code} {resp.data}"
        profile.refresh_from_db()
        uploaded_cv.refresh_from_db()
        assert profile.confirmed_at is not None, "confirmed_at not set"
        assert uploaded_cv.extraction_status == EmployeeCV.ExtractionStatus.CONFIRMED
        timings["profile_confirm"] = time.perf_counter() - t0
        record(
            "Profile confirmation",
            True,
            f"confirmed_at={profile.confirmed_at}, category={profile.category_id}, "
            f"subcategory={profile.subcategory_id}, source={profile.category_source}, "
            f"cv_status={uploaded_cv.extraction_status}",
        )
    except Exception as exc:
        timings["profile_confirm"] = time.perf_counter() - t0
        record("Profile confirmation", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Step 6: CV generation (triggered by confirm post-commit) ----
    t0 = time.perf_counter()
    try:
        generated = (
            EmployeeCV.objects.filter(employee=profile, kind=EmployeeCV.Kind.GENERATED)
            .order_by("-version")
            .first()
        )
        assert generated is not None, "No generated CV row created"
        assert (
            generated.generation_status == EmployeeCV.GenerationStatus.READY
        ), f"generation_status={generated.generation_status}"
        assert generated.is_current is True, "generated CV not is_current"
        timings["cv_generation"] = time.perf_counter() - t0
        record(
            "CV generation",
            True,
            f"generated_cv_id={generated.id}, version={generated.version}, "
            f"generation_status={generated.generation_status}, profile_version={generated.profile_version}",
        )
    except Exception as exc:
        timings["cv_generation"] = time.perf_counter() - t0
        record("CV generation", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Step 7: dashboard ----
    t0 = time.perf_counter()
    try:
        resp = api.get(DASHBOARD)
        assert (
            resp.status_code == 200
        ), f"dashboard failed: {resp.status_code} {resp.data}"
        assert (
            resp.data["next_step"] == "complete"
        ), f"next_step={resp.data['next_step']}"
        assert (
            resp.data["generated_cv_status"] == "ready"
        ), f"generated_cv_status={resp.data['generated_cv_status']}"
        profile.refresh_from_db()
        assert resp.data["profile_version"] == profile.profile_version
        timings["dashboard"] = time.perf_counter() - t0
        record(
            "Dashboard",
            True,
            f"next_step={resp.data['next_step']}, generated_cv_status={resp.data['generated_cv_status']}, "
            f"profile_version={resp.data['profile_version']}",
        )
    except Exception as exc:
        timings["dashboard"] = time.perf_counter() - t0
        record("Dashboard", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Step 8: download ----
    t0 = time.perf_counter()
    try:
        generated.refresh_from_db()
        resp = api.post(CV_DOWNLOAD.format(cv_id=generated.id))
        assert (
            resp.status_code == 200
        ), f"download failed: {resp.status_code} {resp.data}"
        assert (
            "download_url" in resp.data and resp.data["download_url"]
        ), f"no download_url: {resp.data}"
        timings["download"] = time.perf_counter() - t0
        record(
            "Download",
            True,
            f"cv_id={generated.id}, download_url={resp.data['download_url']}",
        )
    except Exception as exc:
        timings["download"] = time.perf_counter() - t0
        record("Download", False, f"{type(exc).__name__}: {exc}")
        raise

    # ---- Final report ----
    total = sum(timings.values())
    print("\n" + "=" * 70)
    print("E2E EMPLOYEE REGISTRATION — TIMING BREAKDOWN")
    print("=" * 70)
    for k, v in timings.items():
        print(f"  {k:20s} {v:8.2f}s")
    print(f"  {'TOTAL':20s} {total:8.2f}s")
    print("=" * 70)
    print("STEP SUMMARY:")
    for name, passed, detail in steps:
        print(f"  [{'PASS' if passed else 'FAIL'}] {name}")
    print("=" * 70)

    # all steps must pass
    assert all(p for _, p, _ in steps), "One or more steps failed (see report above)"
