import razorpay
from django.conf import settings


def create_order(amount, receipt, notes):
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    return client.order.create(
        {"amount": amount, "currency": "INR", "receipt": receipt, "notes": notes}
    )
