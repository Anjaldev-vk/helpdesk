import pytest
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization
from tickets.models import Ticket


@pytest.mark.django_db
def test_stats_are_cached_until_a_ticket_is_created(django_capture_on_commit_callbacks):
    org = Organization.objects.create(name="A", slug="a")
    owner = User.objects.create_user(email="o@test.com", password="x")
    Membership.objects.create(user=owner, organization=org, role="owner")
    client = APIClient()
    client.force_authenticate(owner)
    url = f"/api/orgs/{org.id}/stats/"

    assert client.get(url).data["open"] == 0

    Ticket.objects.create(
        organization=org, created_by=owner, title="Direct", description="x"
    )
    assert client.get(url).data["open"] == 0

    with django_capture_on_commit_callbacks(execute=True):
        created = client.post(
            f"/api/orgs/{org.id}/tickets/",
            {"title": "Via API", "description": "x"},
        )
    assert created.status_code == 201
    assert client.get(url).data["open"] == 2


@pytest.mark.django_db
def test_member_cannot_access_stats():
    org = Organization.objects.create(name="A", slug="a")
    member = User.objects.create_user(email="m@test.com", password="x")
    Membership.objects.create(user=member, organization=org, role="member")
    client = APIClient()
    client.force_authenticate(member)

    assert client.get(f"/api/orgs/{org.id}/stats/").status_code == 403
