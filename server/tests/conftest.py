"""Shared fixtures for the Phase 2 API contract tests.

Test-and-report only: these fixtures exercise the implemented API and never
modify production code. All data is created per-test inside the pytest-django
transaction and rolled back afterwards.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from rest_framework.test import APIClient

User = get_user_model()

PASSWORD = "Phase2TestPass123!"

# ---------------------------------------------------------------------------
# Razorpay client mocking (payment.fetch only)
# ---------------------------------------------------------------------------
#
# confirm_payment() calls _fetch_razorpay_payment() which calls
# _razorpay_client().payment.fetch(payment_id) -- a live Razorpay API call.
# Tests must never hit the live API, so this fixture replaces
# apps.payments.services._razorpay_client with a fake client whose
# payment.fetch() returns controlled responses keyed by payment id.
#
# Signature verification (utility.verify_payment_signature /
# utility.verify_webhook_signature) uses a REAL Razorpay client built from the
# configured secrets, so checkout/webhook HMAC checks still exercise real
# signature logic without touching the network. Only payment.fetch() is faked.
#
# Tests register expected payments via the returned ``register`` callable before
# invoking the verify path:
#     razorpay_mock.register(
#         "pay_verify_ok",
#         order_id="order_verify_ok",
#         amount=50000,
#         currency="INR",
#         status="captured",
#     )


@pytest.fixture
def razorpay_mock(monkeypatch):
    """Replace ``apps.payments.services._razorpay_client`` with a fake client.

    Returns a ``register(payment_id, *, order_id, amount, currency, status)``
    callable that pre-populates the fake client's ``payment.fetch()`` responses.

    No live Razorpay API is called.
    """
    import razorpay
    from django.conf import settings

    _real_client = razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )

    payments_by_id = {}

    class _FakePaymentResource:
        def __init__(self, payments_by_id):
            self._payments = dict(payments_by_id)

        def fetch(self, payment_id):
            if payment_id not in self._payments:
                raise razorpay.errors.BadRequestError(
                    "The id provided does not exist", response=None
                )
            return self._payments[payment_id]

    class _FakeRazorpayClient:
        def __init__(self):
            self.payment = _FakePaymentResource(payments_by_id)
            # Real utility for HMAC signature verification (local, no network).
            self.utility = _real_client.utility

    def _fake_client():
        return _FakeRazorpayClient()

    monkeypatch.setattr("apps.payments.services._razorpay_client", _fake_client)

    def register(
        payment_id,
        *,
        order_id,
        amount,
        currency="INR",
        status="captured",
    ):
        payments_by_id[payment_id] = {
            "id": payment_id,
            "order_id": order_id,
            "amount": amount,
            "currency": currency,
            "status": status,
        }

    return register


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def superadmin(db):
    return User.objects.create_superuser(
        email="phase2-superadmin@twodots.test",
        password=PASSWORD,
        full_name="Phase 2 Super Admin",
    )


@pytest.fixture
def superadmin_client(superadmin):
    client = APIClient()
    client.force_authenticate(user=superadmin)
    return client


@pytest.fixture
def employee(db):
    from apps.employees.models import EmployeeProfile

    u = User.objects.create_user(
        email="phase2-employee@twodots.test",
        password=PASSWORD,
        full_name="Phase 2 Employee",
        role="employee",
    )
    EmployeeProfile.objects.create(user=u)
    return u


@pytest.fixture
def employee_client(employee):
    client = APIClient()
    client.force_authenticate(user=employee)
    return client


@pytest.fixture
def employer(db):
    return User.objects.create_user(
        email="phase2-employer@twodots.test",
        password=PASSWORD,
        full_name="Phase 2 Employer",
        role="employer",
    )


@pytest.fixture
def employer_client(employer):
    client = APIClient()
    client.force_authenticate(user=employer)
    return client


@pytest.fixture
def subadmin_factory(db):
    """Build a subadmin whose permissions come from a permission group."""

    def _make(email, codenames):
        user = User.objects.create_user(
            email=email,
            password=PASSWORD,
            full_name=email,
            role="subadmin",
        )
        group = Group.objects.create(name=f"Phase2 {email}")
        for app_label, codename in codenames:
            group.permissions.add(
                Permission.objects.get(
                    content_type__app_label=app_label, codename=codename
                )
            )
        user.groups.add(group)
        return user

    return _make


@pytest.fixture
def subadmin_none_client(subadmin_factory):
    """Subadmin with no catalogue permissions (must be denied every write)."""
    user = subadmin_factory("phase2-subadmin-none@twodots.test", [])
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def catalog_manager_client(subadmin_factory):
    """Subadmin granted ``manage_categories`` only."""
    user = subadmin_factory(
        "phase2-catalog-manager@twodots.test",
        [("catalog", "manage_categories")],
    )
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def price_manager_client(subadmin_factory):
    """Subadmin granted ``manage_profile_prices`` only."""
    user = subadmin_factory(
        "phase2-price-manager@twodots.test",
        [("pricing", "manage_profile_prices")],
    )
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def settings_manager_client(subadmin_factory):
    """Subadmin granted ``manage_platform_settings`` only."""
    user = subadmin_factory(
        "phase2-settings-manager@twodots.test",
        [("core", "manage_platform_settings")],
    )
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def platform_setting(db):
    """The singleton PlatformSetting row (pk=1) with documented non-secret defaults.

    Migration ``core.0002`` seeds pk=1, so the row already exists whenever the
    migration has run.  Create it only when absent and never overwrite a row
    that exists (an API-configured or migration-seeded singleton) -- a plain
    ``create`` violated the pk=1 singleton constraint with
    ``UNIQUE constraint failed: core_platformsetting.id``.
    """
    from apps.core.models import PlatformSetting

    setting, _created = PlatformSetting.objects.get_or_create(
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
