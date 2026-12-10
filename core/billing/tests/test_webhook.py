import hashlib
import hmac
import json

import pytest
from django.test import Client
from rest_framework.test import APIClient

from accounts.models import User
from billing import gateway
from billing.models import Payment, Subscription
from organizations.models import Membership, Organization

SECRET = "whsec_test"


def post_event(event, event_id="evt_1", secret=SECRET):
    body = json.dumps(event).encode()
    signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return Client().post(
        "/api/billing/webhook/",
        data=body,
        content_type="application/json",
        HTTP_X_RAZORPAY_SIGNATURE=signature,
        HTTP_X_RAZORPAY_EVENT_ID=event_id,
    )


def paid_event(order_id, amount):
    return {
        "event": "order.paid",
        "payload": {
            "order": {"entity": {"id": order_id, "amount_paid": amount}},
            "payment": {"entity": {"id": "pay_1", "order_id": order_id}},
        },
    }


@pytest.fixture(autouse=True)
def webhook_secret(settings):
    settings.RAZORPAY_WEBHOOK_SECRET = SECRET


@pytest.fixture
def payment(db):
    org = Organization.objects.create(name="A", slug="a")
    return Payment.objects.create(
        organization=org, plan="pro", amount=99900, razorpay_order_id="order_1"
    )


def test_paid_event_activates_subscription(payment):
    assert post_event(paid_event("order_1", 99900)).status_code == 200
    payment.refresh_from_db()
    assert payment.status == "paid"
    assert Subscription.objects.get(organization=payment.organization).plan == "pro"


def test_bad_signature_is_rejected(payment):
    assert post_event(paid_event("order_1", 99900), secret="wrong").status_code == 400
    payment.refresh_from_db()
    assert payment.status == "created"


def test_duplicate_event_extends_once(payment):
    assert post_event(paid_event("order_1", 99900), event_id="evt_dup").status_code == 200
    first_end = Subscription.objects.get(organization=payment.organization).current_period_end

    assert post_event(paid_event("order_1", 99900), event_id="evt_dup").status_code == 200
    second_end = Subscription.objects.get(organization=payment.organization).current_period_end

    assert second_end == first_end


def test_wrong_amount_does_not_activate(payment):
    assert post_event(paid_event("order_1", 100), event_id="evt_bad_amt").status_code == 200
    payment.refresh_from_db()
    assert payment.status == "created"
    assert not Subscription.objects.filter(organization=payment.organization).exists()


@pytest.mark.django_db
def test_owner_can_create_order(monkeypatch):
    monkeypatch.setattr(
        gateway, "create_order", lambda amount, receipt, notes: {"id": "order_fake_1"}
    )
    org = Organization.objects.create(name="A", slug="a")
    owner = User.objects.create_user(email="owner@test.com", password="x")
    Membership.objects.create(user=owner, organization=org, role="owner")

    client = APIClient()
    client.force_authenticate(owner)
    res = client.post(f"/api/orgs/{org.id}/billing/orders/", {"plan": "pro"})

    assert res.status_code == 201
    assert res.data["order_id"] == "order_fake_1"
    assert res.data["amount"] == 99900


@pytest.mark.django_db
@pytest.mark.parametrize("role", ["member", "agent"])
def test_member_and_agent_cannot_create_order(monkeypatch, role):
    monkeypatch.setattr(
        gateway, "create_order", lambda amount, receipt, notes: {"id": "order_fake_2"}
    )
    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email=f"{role}@test.com", password="x")
    Membership.objects.create(user=user, organization=org, role=role)

    client = APIClient()
    client.force_authenticate(user)
    res = client.post(f"/api/orgs/{org.id}/billing/orders/", {"plan": "pro"})

    assert res.status_code == 403


@pytest.mark.django_db
def test_client_sent_amount_is_ignored(monkeypatch):
    monkeypatch.setattr(
        gateway, "create_order", lambda amount, receipt, notes: {"id": "order_fake_3"}
    )
    org = Organization.objects.create(name="A", slug="a")
    owner = User.objects.create_user(email="owner2@test.com", password="x")
    Membership.objects.create(user=owner, organization=org, role="owner")

    client = APIClient()
    client.force_authenticate(owner)
    res = client.post(
        f"/api/orgs/{org.id}/billing/orders/",
        {"plan": "pro", "amount": 1},
    )

    assert res.status_code == 201
    stored = Payment.objects.get(razorpay_order_id="order_fake_3")
    assert stored.amount == 99900
