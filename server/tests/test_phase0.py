import subprocess
import sys
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from apps.core.money import paise_to_rupees, rupees_to_paise
from apps.core.tasks import cleanup_expired_uploads, health_check_task


@pytest.mark.django_db
def test_healthz(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.django_db
def test_health_alias_matches_healthz(client):
    # TD-fixall-001: GET /health is an alias of /healthz (same view/payload).
    healthz_resp = client.get("/healthz")
    health_resp = client.get("/health")
    assert healthz_resp.status_code == 200
    assert health_resp.status_code == 200
    assert health_resp.json() == healthz_resp.json()
    assert health_resp.json()["status"] == "ok"


@pytest.mark.django_db
def test_api_root(client):
    resp = client.get("/api/v1/")
    assert resp.status_code == 200
    assert resp.json() == {"detail": "Twodots API v1"}


@pytest.mark.django_db
def test_cors_disabled_by_default(client):
    resp = client.get("/healthz", HTTP_ORIGIN="http://localhost:3000")
    assert resp.status_code == 200
    assert "Access-Control-Allow-Origin" not in resp


@pytest.mark.django_db
def test_create_user_normalizes_email():
    User = get_user_model()
    u = User.objects.create_user(
        email="TEST@Example.com", password="pass12345", full_name="Test"
    )
    assert u.email == "test@example.com"
    assert u.role == User.Role.EMPLOYEE
    assert u.check_password("pass12345")


@pytest.mark.django_db
def test_create_superuser_role():
    User = get_user_model()
    su = User.objects.create_superuser(
        email="admin@example.com", password="pass12345", full_name="Admin"
    )
    assert su.role == User.Role.SUPERADMIN
    assert su.is_staff is True
    assert su.is_superuser is True


def test_money_helpers():
    assert rupees_to_paise("199.99") == 19999
    assert rupees_to_paise(100) == 10000
    assert str(paise_to_rupees(19999)) == "199.99"


@pytest.mark.django_db
def test_seed_command():
    call_command("seed")
    User = get_user_model()
    assert User.objects.filter(email="superadmin@twodots.local").exists()
    assert User.objects.filter(email="demo.employee@twodots.local").exists()
    from apps.catalog.models import Category, Skill, Subcategory
    from apps.pricing.models import ProfilePrice

    assert Category.objects.filter(slug="engineering").exists()
    assert Subcategory.objects.filter(slug="backend").exists()
    assert Skill.objects.filter(slug="python").exists()
    assert ProfilePrice.objects.filter(
        scope_type="category", category__slug="engineering"
    ).exists()
    assert ProfilePrice.objects.filter(
        scope_type="subcategory", subcategory__slug="backend"
    ).exists()


@pytest.mark.django_db
def test_beat_schedule_tasks_exist():
    from server.celery import app

    app.loader.import_default_modules()
    for entry in app.conf.beat_schedule.values():
        assert entry["task"] in app.tasks


@pytest.mark.django_db
def test_noop_tasks_complete():
    assert cleanup_expired_uploads.apply().get()["status"] == "ok"
    assert health_check_task.apply().get() == "healthy"


@pytest.mark.django_db
def test_superuser_can_log_into_admin(client):
    User = get_user_model()
    User.objects.create_superuser(
        email="admin@example.com", password="Pass12345!", full_name="Admin"
    )
    assert client.login(email="admin@example.com", password="Pass12345!")
    resp = client.get("/admin/")
    assert resp.status_code == 200


class _ErrorView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        raise ValidationError({"field": ["bad value"]})


def test_error_envelope():
    factory = APIRequestFactory()
    request = factory.get("/api/v1/boom")
    response = _ErrorView.as_view()(request)
    assert response.status_code == 400
    data = response.data
    assert data["code"] == "invalid"
    assert data["fields"] == {"field": ["bad value"]}


def test_prod_settings_fail_fast():
    code = (
        "import os; os.environ['DJANGO_SETTINGS_MODULE']='server.settings.prod'; "
        "import django; django.setup()"
    )
    server_dir = Path(__file__).resolve().parents[1]
    import os as _os

    env = {k: v for k, v in _os.environ.items()}
    # Force the secret key to be missing even if a .env file exists.
    env["DJANGO_SECRET_KEY"] = ""
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=server_dir,
        env=env,
    )
    assert proc.returncode != 0
    assert "DJANGO_SECRET_KEY" in proc.stderr


def _run_prod_setup(env_overrides):
    """Run django.setup() under prod settings in a subprocess with a clean env."""
    code = (
        "import os; os.environ['DJANGO_SETTINGS_MODULE']='server.settings.prod'; "
        "import django; django.setup(); print('SETUP OK')"
    )
    server_dir = Path(__file__).resolve().parents[1]
    import os as _os

    env = {k: v for k, v in _os.environ.items()}
    env.update(
        {
            "DJANGO_SECRET_KEY": "test-secret-key-for-prod-settings-test-only",
            "DATABASE_URL": "sqlite:////tmp/twodots-prod-settings-test.db",
            "ALLOWED_HOSTS": "localhost",
            # Prod settings require an explicit object-storage bucket before any
            # other validation; use a non-production test value so the subprocess
            # can reach the assertions under test.
            "MINIO_BUCKET": "twodots-test",
            # Explicit empty values override keys loaded from the repository's
            # .env by django-environ inside the subprocess.
            "CORS_ALLOWED_ORIGINS": "",
            "CSRF_TRUSTED_ORIGINS": "",
            "VERCEL_ORIGIN": "",
        }
    )
    for key, value in env_overrides.items():
        if value is None:
            # An empty process value prevents django-environ from reloading a
            # developer .env value inside the subprocess.
            env[key] = ""
        else:
            env[key] = value
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        cwd=server_dir,
        env=env,
    )


def test_prod_settings_reject_console_email():
    # Console email in production would silently drop password-reset mail.
    proc = _run_prod_setup({"EMAIL_URL": "console://", "ALLOW_CONSOLE_EMAIL": None})
    assert proc.returncode != 0
    assert "EMAIL_URL must be an SMTP URL in production" in proc.stderr


def test_prod_settings_allow_console_email_when_flagged():
    # Local Compose stacks opt in explicitly. Prod also requires the Vercel/
    # CORS origin configuration, so simulate a configured deployment here.
    proc = _run_prod_setup(
        {
            "EMAIL_URL": "console://",
            "ALLOW_CONSOLE_EMAIL": "true",
            "CORS_ALLOWED_ORIGINS": "https://app.example.vercel.app",
        }
    )
    assert proc.returncode == 0
    assert "SETUP OK" in proc.stdout


def test_prod_settings_require_cors_origins():
    # Intended fail-fast: prod must know the Vercel frontend origin, otherwise
    # cross-origin/CSRF configuration is incomplete. This must not be relaxed.
    proc = _run_prod_setup(
        {
            "EMAIL_URL": "smtp://user:pass@example.com:587",
            "ALLOW_CONSOLE_EMAIL": None,
            "CORS_ALLOWED_ORIGINS": None,
            "VERCEL_ORIGIN": None,
        }
    )
    assert proc.returncode != 0
    assert (
        "CORS_ALLOWED_ORIGINS or VERCEL_ORIGIN must be set in production" in proc.stderr
    )


@pytest.mark.django_db
def test_seed_command_idempotent():
    call_command("seed")
    User = get_user_model()
    from apps.catalog.models import Category, Skill

    counts_after_first = (
        User.objects.count(),
        Category.objects.count(),
        Skill.objects.count(),
    )
    call_command("seed")
    assert (
        User.objects.count(),
        Category.objects.count(),
        Skill.objects.count(),
    ) == counts_after_first
    assert User.objects.filter(email="subadmin@twodots.local").count() == 1
