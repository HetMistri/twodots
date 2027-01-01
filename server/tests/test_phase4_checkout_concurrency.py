"""Phase 4 tests: checkout idempotency under concurrent duplicate requests.

Covers F22d:

* Two concurrent checkout requests with the same idempotency key return the
  SAME order (not two orders) -- API-level idempotency.
* Idempotency is employer-scoped: a different employer using the same key may
  create a different order (the unique constraint is on (employer,
  idempotency_key)).

The real Razorpay API is not called; ``_create_razorpay_order`` is monkeypatched.

The Order.Status.CREATED reference that previously caused checkout to 500 has
been replaced with Order.Status.PENDING_PAYMENT in apps/employees/views.py,
so checkout idempotency can now be exercised through the API.
"""

import threading

import pytest
from rest_framework import status

from apps.payments.models import Order
from tests.test_phase4_payments import (
    CHECKOUT,
    MOCK_RAZORPAY_ORDER,
    _discoverable_employee,
    _make_cart,
    _make_employer,
    _make_employer_client,
)


def _checkout(client, key, results, index):
    """Fire one checkout request and store the (status_code, data) tuple."""
    resp = client.post(CHECKOUT, {"idempotency_key": key}, format="json")
    results[index] = (resp.status_code, resp.data)


@pytest.mark.django_db(transaction=True)
def test_concurrent_checkout_same_idempotency_key_returns_one_order(monkeypatch):
    """Two concurrent checkouts with the same key → one order, same id.

    Order.Status.CREATED was replaced with Order.Status.PENDING_PAYMENT in
    apps/employees/views.py, so checkout no longer 500s on the idempotency
    path and the test now validates idempotency.
    """
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    employer = _make_employer()
    employee = _discoverable_employee(price_paise=50000)
    _make_cart(employer, [(employee, 50000)])

    results = {}
    t1 = threading.Thread(
        target=_checkout,
        args=(_make_employer_client(employer), "key-concur", results, 0),
    )
    t2 = threading.Thread(
        target=_checkout,
        args=(_make_employer_client(employer), "key-concur", results, 1),
    )
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # Both calls must succeed and return the same order.
    statuses = [s for s, _ in results.values()]
    assert all(
        s in (status.HTTP_200_OK, status.HTTP_201_CREATED) for s in statuses
    ), results
    ids = [d.get("id") for _, d in results.values()]
    assert (
        ids[0] is not None and ids[0] == ids[1]
    ), f"Expected same order id, got {results}"
    assert Order.objects.filter(idempotency_key="key-concur").count() == 1


@pytest.mark.django_db
def test_checkout_idempotency_key_employer_scoped(monkeypatch):
    """Same idempotency key, different employers → different orders allowed."""
    monkeypatch.setattr(
        "apps.employees.views._create_razorpay_order",
        lambda amount, key: MOCK_RAZORPAY_ORDER,
    )
    emp_a = _make_employer(company="Employer A")
    emp_b = _make_employer(company="Employer B")
    employee = _discoverable_employee(price_paise=50000)

    _make_cart(emp_a, [(employee, 50000)])
    _make_cart(emp_b, [(employee, 50000)])

    resp_a = _make_employer_client(emp_a).post(
        CHECKOUT, {"idempotency_key": "shared-key"}, format="json"
    )
    resp_b = _make_employer_client(emp_b).post(
        CHECKOUT, {"idempotency_key": "shared-key"}, format="json"
    )

    assert resp_a.status_code == status.HTTP_201_CREATED, resp_a.data
    assert resp_b.status_code == status.HTTP_201_CREATED, resp_b.data
    assert resp_a.data["id"] != resp_b.data["id"]
    assert Order.objects.filter(idempotency_key="shared-key").count() == 2
