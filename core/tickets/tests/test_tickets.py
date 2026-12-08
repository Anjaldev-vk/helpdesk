import pytest
from rest_framework.test import APIClient

from accounts.models import User
from events.models import OutboxEvent
from organizations.models import Membership, Organization
from tickets.models import Ticket


@pytest.mark.django_db
def test_member_can_create_but_not_update():
    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email="m@test.com", password="x")
    Membership.objects.create(user=user, organization=org, role="member")
    client = APIClient()
    client.force_authenticate(user)
    url = f"/api/orgs/{org.id}/tickets/"

    created = client.post(url, {"title": "Laptop", "description": "Won't start"})
    assert created.status_code == 201

    update = client.patch(f"{url}{created.data['id']}/", {"status": "closed"})
    assert update.status_code == 403


@pytest.mark.django_db
def test_other_company_cannot_access_tickets():
    org_a = Organization.objects.create(name="A", slug="a")
    org_b = Organization.objects.create(name="B", slug="b")
    user_a = User.objects.create_user(email="a@test.com", password="x")
    user_b = User.objects.create_user(email="b@test.com", password="x")
    Membership.objects.create(user=user_a, organization=org_a, role="owner")
    Membership.objects.create(user=user_b, organization=org_b, role="owner")
    ticket_a = Ticket.objects.create(
        organization=org_a, created_by=user_a, title="Secret", description="Private"
    )

    client = APIClient()
    client.force_authenticate(user_b)

    assert client.get(f"/api/orgs/{org_a.id}/tickets/").status_code == 403
    assert client.get(f"/api/orgs/{org_a.id}/tickets/{ticket_a.id}/").status_code == 403
    assert client.get(f"/api/orgs/{org_b.id}/tickets/{ticket_a.id}/").status_code == 404


@pytest.mark.django_db
def test_create_ticket_records_outbox_event():
    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email="m@test.com", password="x")
    Membership.objects.create(user=user, organization=org, role="member")
    client = APIClient()
    client.force_authenticate(user)

    res = client.post(
        f"/api/orgs/{org.id}/tickets/",
        {"title": "VPN down", "description": "Cannot connect"},
    )
    assert res.status_code == 201
    event = OutboxEvent.objects.get()
    assert event.topic == "ticket.created"
    assert event.payload["data"]["ticket_id"] == res.data["id"]