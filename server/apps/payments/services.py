"""Payment service layer: Razorpay order verification, webhook processing,
payment state and entitlement fulfillment.

Pure business logic for :model:`payments.OrderItem`,
:model:`payments.Payment` and :model:`payments.WebhookEvent`. Views translate
service outcomes into HTTP responses; the service raises
:class:`apps.core.exceptions.TwodotsError` subclasses so the DRF exception
handler emits the standard envelope.

All mutating operations run inside ``transaction.atomic``. Monetary values are
integer paise (INR only).
"""

import hashlib
import json
import logging

import razorpay
from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from razorpay.errors import BadRequestError, GatewayError, ServerError
from requests.exceptions import RequestException

from apps.core.audit import record_audit
from apps.core.exceptions import (
    ConflictError,
    NotFoundError,
    TwodotsError,
    ValidationError,
)
from apps.discovery.services import create_entitlement
from apps.payments.models import Order, OrderItem, Payment, RefundRecord, WebhookEvent

logger = logging.getLogger("twodots.payments.services")

_RAZORPAY_AUTHORIZED_EVENTS = ("payment.authorized",)
_RAZORPAY_SUCCESS_EVENTS = (
    "payment.captured",
    "payment.authorized",
    "order.paid",
)
_RAZORPAY_FAILURE_EVENTS = ("payment.failed", "order.failed")


def _razorpay_client():
    return razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    )


def verify_checkout_signature(
    *, razorpay_order_id, razorpay_payment_id, razorpay_signature
):
    """Verify a Razorpay Checkout response signature.

    Returns ``True`` on success. Raises :class:`TwodotsError` with
    ``code="invalid_signature"`` (HTTP 400) when the signature is invalid.
    """
    try:
        _razorpay_client().utility.verify_payment_signature(
            {
                "razorpay_order_id": razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
                "razorpay_signature": razorpay_signature,
            }
        )
    except razorpay.errors.SignatureVerificationError as exc:
        logger.warning(
            "invalid razorpay checkout signature for order %s", razorpay_order_id
        )
        raise TwodotsError(
            message="invalid_signature",
            code="invalid_signature",
            status_code=400,
        ) from exc
    return True


def verify_webhook_signature(*, raw_body, signature):
    """Verify a Razorpay webhook signature against the raw request body.

    Returns ``True`` on success. Raises :class:`TwodotsError` with
    ``code="invalid_webhook_signature"`` (HTTP 400) when verification fails.
    """
    try:
        _razorpay_client().utility.verify_webhook_signature(
            raw_body.decode("utf-8"), signature, settings.RAZORPAY_WEBHOOK_SECRET
        )
    except razorpay.errors.SignatureVerificationError as exc:
        logger.warning("invalid razorpay webhook signature")
        raise TwodotsError(
            message="invalid_webhook_signature",
            code="invalid_webhook_signature",
            status_code=400,
        ) from exc
    return True


def _fetch_razorpay_payment(*, payment_id):
    """Fetch a Razorpay payment server-side (defense in depth).

    The Razorpay API is the source of truth for a payment's amount, currency,
    order association and status. This is called *before* fulfillment and
    **fails closed**: any Razorpay API or network error aborts fulfillment
    with a 502 so no entitlement is granted on an unverified payment.

    ``requests`` transport errors (timeout, connection refused, DNS, ...) and
    Razorpay API errors (4xx/5xx) are converted into a controlled
    :class:`TwodotsError`; unexpected exceptions propagate so they surface
    rather than being silently swallowed.
    """
    try:
        return _razorpay_client().payment.fetch(payment_id)
    except (BadRequestError, GatewayError, ServerError, RequestException) as exc:
        logger.warning(
            "razorpay payment fetch failed for %s: %s",
            payment_id,
            exc,
            exc_info=True,
        )
        raise TwodotsError(
            message="payment_fetch_failed",
            code="payment_fetch_failed",
            status_code=502,
        ) from exc


def _verify_razorpay_payment(*, razorpay_payment, order):
    """Verify a server-fetched Razorpay payment against the local order.

    Fail closed: amount must equal ``order.total_paise`` (integer paise), the
    currency must be INR, the Razorpay order_id must match the local order's
    razorpay_order_id, and the payment status must be a terminal success
    status (captured/authorized; see OQ-026 for capture-mode policy).
    Raises :class:`TwodotsError` (HTTP 400) on any mismatch.
    """
    amount = razorpay_payment.get("amount")
    currency = razorpay_payment.get("currency")
    razorpay_order_id = razorpay_payment.get("order_id")
    status = razorpay_payment.get("status")

    if amount is None:
        raise TwodotsError(
            message="payment_amount_missing",
            code="payment_amount_missing",
            status_code=400,
        )
    try:
        amount_paise = int(amount)
    except (TypeError, ValueError) as exc:
        raise TwodotsError(
            message="payment_amount_invalid",
            code="payment_amount_invalid",
            status_code=400,
        ) from exc
    if amount_paise != order.total_paise:
        raise TwodotsError(
            message="payment_amount_mismatch",
            code="payment_amount_mismatch",
            status_code=400,
        )
    if currency != "INR":
        raise TwodotsError(
            message="payment_currency_mismatch",
            code="payment_currency_mismatch",
            status_code=400,
        )
    if order.razorpay_order_id and razorpay_order_id != order.razorpay_order_id:
        raise TwodotsError(
            message="payment_order_mismatch",
            code="payment_order_mismatch",
            status_code=400,
        )
    if status not in ("captured", "authorized"):
        raise TwodotsError(
            message="payment_not_terminal",
            code="payment_not_terminal",
            status_code=400,
        )


def record_webhook_event(*, event_id, event_type, raw_body, signature_verified_at=None):
    """Record a verified Razorpay webhook event idempotently.

    Computes ``payload_hash = sha256(raw_body)`` and uses ``get_or_create`` on
    ``event_id``. If the event already exists, returns the existing record
    without error.

    Returns ``(event, created)``.
    """
    payload_hash = hashlib.sha256(raw_body).hexdigest()
    defaults = {
        "event_type": event_type,
        "payload_hash": payload_hash,
        # A freshly recorded event is "received"; the handler promotes it to
        # "processed" only after successful handling, or to "failed" on error.
        "processing_status": "received",
    }
    if signature_verified_at is not None:
        defaults["signature_verified_at"] = signature_verified_at

    event, created = WebhookEvent.objects.get_or_create(
        event_id=event_id,
        defaults=defaults,
    )
    return event, created


def _extract_razorpay_ids(payload):
    """Extract ``(order_id, payment_id)`` from a Razorpay webhook payload.

    Handles ``payment.captured``/``payment.failed`` (payment entity) and
    ``order.paid``/``order.failed`` (order entity) shapes.
    """
    payload_obj = payload.get("payload", {}) if isinstance(payload, dict) else {}
    payment_entity = payload_obj.get("payment", {}).get("entity", {})
    order_entity = payload_obj.get("order", {}).get("entity", {})

    order_id = payment_entity.get("order_id") or order_entity.get("id")
    payment_id = payment_entity.get("id")
    return order_id, payment_id


def _is_success_event(event_type, payload):
    if event_type in _RAZORPAY_SUCCESS_EVENTS:
        return True
    payload_obj = payload.get("payload", {}) if isinstance(payload, dict) else {}
    event = payload_obj.get("event") or payload.get("event")
    return event in _RAZORPAY_SUCCESS_EVENTS


def _is_failure_event(event_type, payload):
    if event_type in _RAZORPAY_FAILURE_EVENTS:
        return True
    payload_obj = payload.get("payload", {}) if isinstance(payload, dict) else {}
    event = payload_obj.get("event") or payload.get("event")
    return event in _RAZORPAY_FAILURE_EVENTS


def _is_authorized_event(event_type, payload):
    if event_type in _RAZORPAY_AUTHORIZED_EVENTS:
        return True
    payload_obj = payload.get("payload", {}) if isinstance(payload, dict) else {}
    event = payload_obj.get("event") or payload.get("event")
    return event in _RAZORPAY_AUTHORIZED_EVENTS


def _create_entitlements_for_order(*, employer, order, payment):
    """Create a PurchaseEntitlement for each unpaid OrderItem on the order.

    Idempotent: :func:`apps.discovery.services.create_entitlement` uses
    ``get_or_create`` on (employer, employee), so duplicate processing is safe.
    Records its own ``purchase.entitlement_created`` audit.
    """
    for item in order.items.all():
        employee = item.employee
        create_entitlement(
            employer=employer,
            employee=employee,
            order_item=item,
            order=order,
            payment=payment,
            price_paise=item.unit_price_paise,
        )


def confirm_payment(*, order, razorpay_payment_id, razorpay_signature):
    """Confirm a payment after signature verification. Atomic.

    Locks the Order row with ``select_for_update``. Idempotent: if the order is
    already PAID, returns the existing Payment without changes.

    Defense in depth (F8): before fulfillment, the payment is fetched
    server-side from Razorpay and its amount, currency, order association and
    status are verified against the local order. Any Razorpay API or network
    failure fails closed (no fulfillment). Verifies the order's amount/currency
    association (total_paise must be positive and currency must be INR), creates
    a confirmed Payment record, marks the Order PAID, creates
    PurchaseEntitlements for each unpaid OrderItem, and records audit events.

    Returns the Payment.
    """
    record_audit(
        actor=order.employer,
        action="payment.signature_verified",
        target_type="order",
        target_id=order.id,
        metadata={
            "razorpay_payment_id": razorpay_payment_id,
            "order_id": order.id,
        },
    )

    # Validate order-level amount/currency BEFORE calling Razorpay. The passed-in
    # order's currency/total_paise are server-set and immutable, so this is safe
    # without a lock. This ensures invalid orders fail fast (400) without a
    # Razorpay fetch/network call.
    if order.currency != "INR":
        raise TwodotsError(
            message="unsupported_currency",
            code="unsupported_currency",
            status_code=400,
        )
    if not order.total_paise or order.total_paise <= 0:
        raise TwodotsError(
            message="invalid_amount",
            code="invalid_amount",
            status_code=400,
        )

    # F8: server-side Razorpay payment fetch (fail closed). Performed outside
    # the transaction so a Razorpay outage never holds a database row lock.
    razorpay_payment = _fetch_razorpay_payment(payment_id=razorpay_payment_id)

    with transaction.atomic():
        order = Order.objects.select_for_update().filter(pk=order.pk).first()
        if order is None:
            raise NotFoundError("Order not found.")

        if order.status == Order.Status.PAID:
            # Idempotent replay: return the current payment without changes.
            payment = getattr(order, "payment", None)
            if payment is None:
                payment = Payment.objects.filter(order=order).first()
            if payment is not None:
                return payment

        # Re-validate amount/currency against the locked order (defense in depth;
        # the values are immutable server-side, so this mirrors the pre-fetch
        # check under the row lock).
        if order.currency != "INR":
            raise TwodotsError(
                message="unsupported_currency",
                code="unsupported_currency",
                status_code=400,
            )
        if not order.total_paise or order.total_paise <= 0:
            raise TwodotsError(
                message="invalid_amount",
                code="invalid_amount",
                status_code=400,
            )

        # F8: verify the server-fetched Razorpay payment against the locked
        # order (amount, currency, order_id, terminal status).
        _verify_razorpay_payment(razorpay_payment=razorpay_payment, order=order)

        # Persist the canonical internal status: a successfully verified payment is
        # "confirmed" regardless of the provider's terminal status label
        # ("captured" / "authorized"). Kept identical to the webhook path.
        payment = Payment.objects.create(
            order=order,
            razorpay_payment_id=razorpay_payment_id,
            razorpay_signature=razorpay_signature,
            amount_paise=order.total_paise,
            currency="INR",
            status=Payment.Status.CONFIRMED,
            verified_at=timezone.now(),
        )

        order.status = Order.Status.PAID
        order.razorpay_payment_id = razorpay_payment_id
        order.save(update_fields=["status", "razorpay_payment_id", "updated_at"])

        _create_entitlements_for_order(
            employer=order.employer, order=order, payment=payment
        )

        record_audit(
            actor=order.employer,
            action="payment.confirmed",
            target_type="payment",
            target_id=payment.id,
            metadata={
                "order_id": order.id,
                "amount_paise": order.total_paise,
                "currency": order.currency,
            },
        )

    return payment


def handle_webhook_event(*, event_id, event_type, payload, webhook_event=None):
    """Process a verified webhook event idempotently.

    Parses the payload, extracts the Razorpay order/payment ids, finds the
    Order by ``razorpay_order_id``, and fulfills or fails it based on the
    event type. Duplicate events for an already-PAID order are ignored
    (BR-PAY-005); late failure events never regress a PAID order.

    The whole handling runs inside a single ``transaction.atomic()`` block and
    ``select_for_update`` is taken *inside* that block (F9), so the row lock is
    held only for the duration of the state change. On successful handling the
    passed ``webhook_event`` is promoted to ``processing_status='processed'``;
    on any failure an exception is raised so the caller (the webhook view) can
    record ``'failed'`` and return a non-2xx status for Razorpay retry (F7).
    Failure payments use ``get_or_create`` so repeat failure webhooks are
    idempotent and never raise ``IntegrityError`` (F10).
    """
    try:
        payload_data = payload if isinstance(payload, dict) else json.loads(payload)
    except (ValueError, TypeError) as exc:
        raise TwodotsError(
            message="invalid_payload",
            code="invalid_payload",
            status_code=400,
        ) from exc

    record_audit(
        action="payment.webhook_verified",
        target_type="webhook_event",
        target_id=event_id,
        metadata={"event_type": event_type},
    )

    order_id, payment_id = _extract_razorpay_ids(payload_data)
    if not order_id:
        raise TwodotsError(
            message="missing_order_id",
            code="missing_order_id",
            status_code=400,
        )

    result = None
    with transaction.atomic():
        # F9: select_for_update is taken inside the atomic block.
        try:
            order = Order.objects.select_for_update().get(razorpay_order_id=order_id)
        except Order.DoesNotExist as exc:
            raise NotFoundError("Order not found for razorpay order id.") from exc

        # Duplicate event safety: an already-PAID order means fulfillment
        # already happened (BR-PAY-005). Do not regress on late events.
        if order.status == Order.Status.PAID:
            result = order.payment

        elif _is_success_event(event_type, payload_data):
            if order.status in (Order.Status.PAID, Order.Status.FAILED):
                result = order.payment
            else:
                if not order.total_paise or order.total_paise <= 0:
                    raise TwodotsError(
                        message="invalid_amount",
                        code="invalid_amount",
                        status_code=400,
                    )

                payment = Payment.objects.create(
                    order=order,
                    razorpay_payment_id=payment_id,
                    razorpay_signature="",
                    amount_paise=order.total_paise,
                    currency="INR",
                    status=Payment.Status.CONFIRMED,
                    verified_at=timezone.now(),
                )

                order.status = Order.Status.PAID
                order.razorpay_payment_id = payment_id
                order.save(
                    update_fields=["status", "razorpay_payment_id", "updated_at"]
                )

                _create_entitlements_for_order(
                    employer=order.employer, order=order, payment=payment
                )

                record_audit(
                    actor=order.employer,
                    action="payment.confirmed",
                    target_type="payment",
                    target_id=payment.id,
                    metadata={
                        "order_id": order.id,
                        "amount_paise": order.total_paise,
                        "currency": order.currency,
                        "source": "webhook",
                        "event_type": event_type,
                    },
                )
                result = payment

        elif _is_failure_event(event_type, payload_data):
            if order.status == Order.Status.FAILED:
                # Idempotent replay: return the existing failure payment.
                payment, _created = Payment.objects.get_or_create(
                    order=order,
                    defaults={
                        "razorpay_payment_id": payment_id,
                        "razorpay_signature": "",
                        "amount_paise": order.total_paise,
                        "currency": order.currency,
                        "status": Payment.Status.FAILED,
                        "verified_at": timezone.now(),
                    },
                )
                result = payment
            else:
                # First failure event for this order.
                order.status = Order.Status.FAILED
                if payment_id:
                    order.razorpay_payment_id = payment_id
                order.save(
                    update_fields=["status", "razorpay_payment_id", "updated_at"]
                )

                # F10: get_or_create is idempotent; a repeat failure webhook for
                # the same order returns the existing payment instead of raising
                # IntegrityError (Payment.order is a OneToOneField).
                payment, _created = Payment.objects.get_or_create(
                    order=order,
                    defaults={
                        "razorpay_payment_id": payment_id,
                        "razorpay_signature": "",
                        "amount_paise": order.total_paise,
                        "currency": order.currency,
                        "status": Payment.Status.FAILED,
                        "verified_at": timezone.now(),
                    },
                )

                record_audit(
                    actor=order.employer,
                    action="payment.failed",
                    target_type="order",
                    target_id=order.id,
                    metadata={
                        "payment_id": payment_id,
                        "event_type": event_type,
                        "source": "webhook",
                    },
                )
                result = payment

        else:
            # Unknown event type: acknowledge but do not change state.
            logger.warning("unhandled razorpay webhook event type: %s", event_type)
            result = None

        # F7: promote the webhook event to "processed" only after successful
        # handling, inside the same transaction as the state change.
        if webhook_event is not None:
            webhook_event.processing_status = "processed"
            webhook_event.save(update_fields=["processing_status", "updated_at"])

    return result


def create_order_items(*, order, cart_items):
    """Create immutable OrderItem rows from cart items. One per cart item.

    Returns the list of created OrderItems.
    """
    order_items = []
    for cart_item in cart_items:
        employee = cart_item.employee
        profile_price = cart_item.profile_price
        item = OrderItem.objects.create(
            order=order,
            employee=employee,
            profile_price=profile_price,
            category_label=employee.category.name if employee.category else "",
            subcategory_label=(
                employee.subcategory.name
                if employee.subcategory_id and employee.subcategory
                else ""
            ),
            price_version=profile_price.version if profile_price else 0,
            unit_price_paise=cart_item.unit_price_paise,
            currency=cart_item.currency,
        )
        order_items.append(item)
    return order_items


def mark_order_failed(*, order, razorpay_payment_id=None):
    """Mark an order as failed. No entitlement is created."""
    with transaction.atomic():
        order = Order.objects.select_for_update().filter(pk=order.pk).first()
        if order is None:
            raise NotFoundError("Order not found.")
        if order.status in (Order.Status.PAID, Order.Status.FAILED):
            return order

        order.status = Order.Status.FAILED
        if razorpay_payment_id:
            order.razorpay_payment_id = razorpay_payment_id
        order.save(update_fields=["status", "razorpay_payment_id", "updated_at"])

        record_audit(
            actor=order.employer,
            action="payment.failed",
            target_type="order",
            target_id=order.id,
            metadata={"payment_id": razorpay_payment_id},
        )
    return order


# ---------------------------------------------------------------------------
# Refund intent service (record only; no money movement)
# ---------------------------------------------------------------------------

# TODO(OBR-024): Refund evidence/approval rules are an open product decision.
# This service intentionally records a PENDING refund intent only. It does not
# call Razorpay, does not move money, does not change order/payment status,
# does not grant or revoke entitlements, and never auto-finalizes. Finalization
# (who may approve, required evidence, partial/entitlement effects, Razorpay
# payout) must be implemented only after OBR-024 is resolved.

_REFUNDABLE_PAYMENT_STATUSES = {"authorized", "captured", "confirmed"}
_NON_REFUNDABLE_ORDER_STATUSES = {Order.Status.CANCELLED, Order.Status.REFUNDED}

# Refunded amounts counted against the remaining refundable amount. A FAILED
# refund did not move money, so it does not reduce what is left to refund.
_REFUND_SENTINEL_STATUSES = {RefundRecord.Status.PENDING, RefundRecord.Status.SUCCEEDED}


def _refunded_amount_paise(*, payment):
    """Total already-refunded amount for a payment (excluding failed intents)."""
    total = (
        RefundRecord.objects.filter(payment=payment)
        .exclude(status=RefundRecord.Status.FAILED)
        .aggregate(total=Sum("amount_paise"))["total"]
    )
    return total or 0


def create_refund(
    *,
    payment_id,
    razorpay_refund_id,
    amount_paise,
    reason,
    initiated_by,
):
    """Record a refund intent against a verified payment. Atomic.

    Idempotent with respect to ``razorpay_refund_id``: a duplicate provider
    refund ID is rejected rather than creating a second row (the unique
    constraint backstops concurrent requests).

    Raises :class:`apps.core.exceptions.TwodotsError` subclasses so views emit
    the standard error envelope.
    """
    razorpay_refund_id = (razorpay_refund_id or "").strip()
    if not razorpay_refund_id:
        raise ValidationError("razorpay_refund_id is required.")
    if not amount_paise or amount_paise <= 0:
        raise ValidationError("amount_paise must be greater than zero.")

    try:
        with transaction.atomic():
            payment = (
                Payment.objects.select_for_update()
                .select_related("order")
                .filter(pk=payment_id)
                .first()
            )
            if payment is None:
                raise NotFoundError("Payment not found.")

            order = payment.order
            if order is None:
                raise NotFoundError("Order not found for payment.")
            if order.status != Order.Status.PAID:
                raise ConflictError(
                    "Refunds require a paid order.",
                    code="order_not_paid",
                )
            if payment.status not in _REFUNDABLE_PAYMENT_STATUSES:
                raise ConflictError(
                    "Payment is not in a refundable state.",
                    code="payment_not_refundable",
                )

            existing = RefundRecord.objects.filter(
                razorpay_refund_id=razorpay_refund_id
            ).first()
            if existing is not None:
                raise ConflictError(
                    "A refund with this Razorpay refund ID already exists.",
                    code="duplicate_refund",
                )

            remaining = payment.amount_paise - _refunded_amount_paise(payment=payment)
            if amount_paise > remaining:
                raise ValidationError(
                    "Refund amount exceeds the remaining refundable amount.",
                    code="refund_exceeds_remaining",
                    fields={
                        "amount_paise": [f"Maximum remaining is {remaining} paise."]
                    },
                )

            refund = RefundRecord.objects.create(
                payment=payment,
                order=order,
                razorpay_refund_id=razorpay_refund_id,
                amount_paise=amount_paise,
                status=RefundRecord.Status.PENDING,
                reason=reason or "",
                initiated_by=initiated_by,
            )

            record_audit(
                actor=initiated_by,
                action="refund.intent_recorded",
                target_type="refund_record",
                target_id=refund.id,
                metadata={
                    "payment_id": payment.id,
                    "order_id": order.id,
                    "amount_paise": amount_paise,
                    "razorpay_refund_id": razorpay_refund_id,
                    "status": refund.status,
                },
                fail_closed=True,
            )
            return refund
    except IntegrityError:
        # Unique constraint on razorpay_refund_id: concurrent duplicate request.
        raise ConflictError(
            "A refund with this Razorpay refund ID already exists.",
            code="duplicate_refund",
        )
