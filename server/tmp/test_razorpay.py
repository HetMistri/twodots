import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings.dev")
django.setup()
import razorpay
from django.conf import settings

print("KEY_ID:", settings.RAZORPAY_KEY_ID)
print("WEBHOOK_SECRET:", repr(settings.RAZORPAY_WEBHOOK_SECRET))

client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

# Test 1: Order creation
import uuid

receipt = "order_" + str(uuid.uuid4())[:8]
order = client.order.create({
    "amount": 50000,
    "currency": "INR",
    "receipt": receipt,
    "payment_capture": 1,
})
print("ORDER:", order)
assert order["id"].startswith("order_"), order["id"]
assert order["amount"] == 50000
assert order["currency"] == "INR"
assert order["status"] == "created"
assert order["receipt"] == receipt
print("TEST1 PASS")

# Test 2: signature verification with HMAC
import hashlib
import hmac

order_id = order["id"]
payment_id = "pay_test_123"
sig = hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
print("generated sig:", sig)
# valid
client.utility.verify_payment_signature({
    "razorpay_order_id": order_id,
    "razorpay_payment_id": payment_id,
    "razorpay_signature": sig,
})
print("valid sig accepted by SDK")
# invalid
try:
    client.utility.verify_payment_signature({
        "razorpay_order_id": order_id,
        "razorpay_payment_id": payment_id,
        "razorpay_signature": "bad",
    })
    print("ERROR: invalid sig accepted")
except razorpay.errors.SignatureVerificationError as e:
    print("invalid sig rejected:", e)
print("TEST2 SDK PASS")
