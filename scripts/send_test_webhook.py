import hashlib
import hmac
import json
import os
import sys
import urllib.request
import uuid
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

order_id, amount = sys.argv[1], int(sys.argv[2])
event_id = sys.argv[3] if len(sys.argv) > 3 else uuid.uuid4().hex

body = json.dumps({
    "event": "order.paid",
    "payload": {
        "order": {"entity": {"id": order_id, "amount_paid": amount}},
        "payment": {"entity": {"id": "pay_" + uuid.uuid4().hex[:10], "order_id": order_id}},
    },
}).encode()
signature = hmac.new(
    os.environ["RAZORPAY_WEBHOOK_SECRET"].encode(), body, hashlib.sha256
).hexdigest()

request = urllib.request.Request(
    "http://127.0.0.1:8000/api/billing/webhook/",
    data=body,
    method="POST",
    headers={
        "Content-Type": "application/json",
        "X-Razorpay-Signature": signature,
        "X-Razorpay-Event-Id": event_id,
    },
)
print(urllib.request.urlopen(request).status)
