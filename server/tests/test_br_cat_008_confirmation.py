"""BR-CAT-008 price-change confirmation flow tests.

Covers:
* Price mismatch at checkout -> 409 ``price_changed`` with confirmation token.
* Confirmation endpoint requires authentication (401 unauthenticated).
* Confirmed cart proceeds through checkout at ``confirmed_price_paise``.
* Confirmation is single-use (invalidated after checkout consumes it).
* Confirmation invalidated on subsequent price change / expiry.
* Invalid / expired token rejected.
* Cart ownership enforced (employer can only confirm their own cart).
"""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from tests.test_phase4_payments import (
    CHECKOUT,
    MOCK_RAZORPAY_ORDER,
    _discoverable_employee,
    _make_cart,
    _make_employer,
    _make_employer_client,
)

CONFIRM = "/api/v1/employees/checkout/confirm/{cart_id}"


def _confirm_url(cart):
    return CONFIRM.format(cart_id=cart.id)


@pytest.mark.django_db
def test_price_mismatch_returns_409_with_token(monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    cart = _make_cart(employer, [(employee, 50000)])

    # Stale unit price -> mismatch against the current 50000 price.
    item = cart.items.first()
    item.unit_price_paise = 40000
    item.save(update_fields=["unit_price_paise"])

    client = _make_employer_client(employer)
    resp = client.post(CHECKOUT, {"idempotency_key": "key-mismatch"}, format="json")

    assert resp.status_code == status.HTTP_409_CONFLICT, resp.data
    assert resp.data["code"] == "price_changed"
    assert "confirmation_token" in resp.data["fields"]
    token = resp.data["fields"]["confirmation_token"]
    assert token

    cart.refresh_from_db()
    assert cart.price_confirmation_required is True
    assert cart.confirmation_token == token
    assert cart.confirmed_price_paise == 50000


@pytest.mark.django_db
def test_confirmation_requires_authentication():
    api = APIClient()
    resp = api.post(
        "/api/v1/employees/checkout/confirm/1", {"token": "x"}, format="json"
    )
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_confirmed_cart_proceeds_at_confirmed_price(monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    cart = _make_cart(employer, [(employee, 50000)])

    item = cart.items.first()
    item.unit_price_paise = 40000
    item.save(update_fields=["unit_price_paise"])

    client = _make_employer_client(employer)
    # First checkout: price mismatch -> 409 + token
    resp1 = client.post(CHECKOUT, {"idempotency_key": "key-c1"}, format="json")
    assert resp1.status_code == status.HTTP_409_CONFLICT
    token = resp1.data["fields"]["confirmation_token"]

    # Confirm the revised price.
    resp_confirm = client.post(_confirm_url(cart), {"token": token}, format="json")
    assert resp_confirm.status_code == status.HTTP_200_OK, resp_confirm.data
    assert resp_confirm.data["confirmed"] is True
    assert resp_confirm.data["confirmed_price_paise"] == 50000

    cart.refresh_from_db()
    assert cart.price_confirmation_required is False
    assert cart.confirmation_token == token  # still present until consumed

    # Second checkout: proceeds at confirmed price.
    resp2 = client.post(CHECKOUT, {"idempotency_key": "key-c2"}, format="json")
    assert resp2.status_code == status.HTTP_201_CREATED, resp2.data
    assert resp2.data["total_paise"] == 50000

    # Single-use: confirmation consumed.
    cart.refresh_from_db()
    assert cart.confirmation_token is None
    assert cart.price_confirmed_at is None
    assert cart.confirmed_price_paise is None


@pytest.mark.django_db
def test_confirmation_single_use_invalidates_token(monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    cart = _make_cart(employer, [(employee, 50000)])

    item = cart.items.first()
    item.unit_price_paise = 40000
    item.save(update_fields=["unit_price_paise"])

    client = _make_employer_client(employer)
    resp1 = client.post(CHECKOUT, {"idempotency_key": "key-su1"}, format="json")
    token = resp1.data["fields"]["confirmation_token"]
    client.post(_confirm_url(cart), {"token": token}, format="json")
    client.post(CHECKOUT, {"idempotency_key": "key-su2"}, format="json")

    # Reusing the old token now must fail.
    resp = client.post(_confirm_url(cart), {"token": token}, format="json")
    assert resp.status_code in (
        status.HTTP_409_CONFLICT,
        status.HTTP_400_BAD_REQUEST,
    ), resp.data
    assert resp.data["code"] in ("confirmation_token_invalid", "confirmation_not_found")


@pytest.mark.django_db
def test_invalid_token_rejected():
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    cart = _make_cart(employer, [(employee, 50000)])

    client = _make_employer_client(employer)
    resp = client.post(_confirm_url(cart), {"token": "not-a-real-token"}, format="json")
    assert resp.status_code == status.HTTP_409_CONFLICT, resp.data
    assert resp.data["code"] in ("confirmation_token_invalid", "confirmation_not_found")


@pytest.mark.django_db
def test_cart_ownership_enforced():
    employer_a = _make_employer(company="A")
    employer_b = _make_employer(company="B")
    employee = _discoverable_employee(price_paise=50000)
    cart = _make_cart(employer_a, [(employee, 50000)])

    client_b = _make_employer_client(employer_b)
    resp = client_b.post(_confirm_url(cart), {"token": "any"}, format="json")
    assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.data
    assert resp.data["code"] == "cart_owner_only"


@pytest.mark.django_db
def test_confirmation_invalidated_on_subsequent_price_change(monkeypatch):
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    cart = _make_cart(employer, [(employee, 50000)])

    item = cart.items.first()
    item.unit_price_paise = 40000
    item.save(update_fields=["unit_price_paise"])

    client = _make_employer_client(employer)
    resp1 = client.post(CHECKOUT, {"idempotency_key": "key-iv1"}, format="json")
    token1 = resp1.data["fields"]["confirmation_token"]
    client.post(_confirm_url(cart), {"token": token1}, format="json")

    # Expire the confirmation by backdating price_confirmed_at.
    cart.refresh_from_db()
    cart.price_confirmed_at = timezone.now() - timedelta(seconds=2000)
    cart.save(update_fields=["price_confirmed_at"])

    # Change price again (new mismatch).
    item = cart.items.first()
    item.unit_price_paise = 30000
    item.save(update_fields=["unit_price_paise"])

    resp2 = client.post(CHECKOUT, {"idempotency_key": "key-iv2"}, format="json")
    assert resp2.status_code == status.HTTP_409_CONFLICT, resp2.data
    assert resp2.data["code"] == "price_changed"
    token2 = resp2.data["fields"]["confirmation_token"]
    assert token2 != token1

    cart.refresh_from_db()
    assert cart.confirmation_token == token2
