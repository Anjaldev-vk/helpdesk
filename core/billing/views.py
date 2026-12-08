import hashlib
import hmac
import json
import logging
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from organizations.permissions import IsOrgMember, IsOrgOwner

from . import gateway
from .models import Payment, Subscription, WebhookEvent
from .plans import PERIOD_DAYS, PLANS

logger = logging.getLogger(__name__)


class OrderCreateSerializer(serializers.Serializer):
    plan = serializers.ChoiceField(choices=list(PLANS))


class BillingStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOrgMember]

    def get(self, request, org_id):
        sub = Subscription.objects.filter(organization_id=org_id).first()
        end = sub.current_period_end if sub else None
        active = bool(end and end > timezone.now())
        return Response({"plan": sub.plan if active else "free", "current_period_end": end})


class CreateOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOrgOwner]

    def post(self, request, org_id):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = serializer.validated_data["plan"]
        amount = PLANS[plan]["amount"]  # the server decides the price

        order = gateway.create_order(
            amount,
            receipt=f"o{org_id}-{uuid.uuid4().hex[:12]}",
            notes={"org_id": str(org_id), "plan": plan},
        )
        Payment.objects.create(
            organization_id=org_id,
            plan=plan,
            amount=amount,
            razorpay_order_id=order["id"],
        )
        return Response({
            "order_id": order["id"],
            "amount": amount,
            "currency": "INR",
            "key_id": settings.RAZORPAY_KEY_ID,
        }, status=201)


def valid_signature(body: bytes, signature: str) -> bool:
    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def activate(payment):
    subscription, _ = Subscription.objects.select_for_update().get_or_create(
        organization=payment.organization
    )
    now = timezone.now()
    end = subscription.current_period_end
    start = end if end and end > now else now  # renewing early extends the period
    subscription.plan = payment.plan
    subscription.current_period_end = start + timedelta(days=PERIOD_DAYS)
    subscription.save()


def handle_event(event):
    kind = event.get("event")
    data = event.get("payload", {})

    if kind == "order.paid":
        order = data["order"]["entity"]
        entity = data["payment"]["entity"]
        payment = Payment.objects.select_for_update().filter(
            razorpay_order_id=order["id"]
        ).first()
        if payment is None or payment.status == Payment.Status.PAID:
            return
        if order.get("amount_paid") != payment.amount:
            logger.error("Amount mismatch for order %s", order["id"])
            return
        payment.status = Payment.Status.PAID
        payment.razorpay_payment_id = entity["id"]
        payment.save(update_fields=["status", "razorpay_payment_id"])
        activate(payment)

    elif kind == "payment.failed":
        entity = data["payment"]["entity"]
        # Only move created -> failed; a later successful retry must still win
        Payment.objects.filter(
            razorpay_order_id=entity.get("order_id"),
            status=Payment.Status.CREATED,
        ).update(status=Payment.Status.FAILED, razorpay_payment_id=entity["id"])


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    body = request.body  # raw bytes; the signature covers exactly these
    if not valid_signature(body, request.headers.get("X-Razorpay-Signature", "")):
        return HttpResponse(status=400)
    event_id = request.headers.get("X-Razorpay-Event-Id", "")
    if not event_id:
        return HttpResponse(status=400)
    try:
        event = json.loads(body)
    except ValueError:
        return HttpResponse(status=400)

    with transaction.atomic():
        _, created = WebhookEvent.objects.get_or_create(
            event_id=event_id, defaults={"event_type": str(event.get("event", ""))[:50]}
        )
        if not created:
            return HttpResponse(status=200)  # duplicate delivery
        handle_event(event)
    return HttpResponse(status=200)
