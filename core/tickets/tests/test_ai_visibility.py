import pytest
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization
from tickets.models import Ticket


@pytest.mark.django_db
def test_ai_fields_visible_to_agent_only():
    org = Organization.objects.create(name="A", slug="a")
    member = User.objects.create_user(email="member@test.com", password="x")
    agent = User.objects.create_user(email="agent@test.com", password="x")
    Membership.objects.create(user=member, organization=org, role="member")
    Membership.objects.create(user=agent, organization=org, role="agent")
    ticket = Ticket.objects.create(
        organization=org,
        created_by=member,
        title="VPN",
        description="Cannot connect",
        ai_category="it",
        ai_priority="high",
        ai_draft="Restart the VPN client.",
        ai_sources=["vpn.md"],
        ai_needs_human=False,
    )

    agent_client = APIClient()
    agent_client.force_authenticate(agent)
    agent_res = agent_client.get(f"/api/orgs/{org.id}/tickets/{ticket.id}/")
    assert agent_res.status_code == 200
    assert agent_res.data["ai_draft"] == "Restart the VPN client."

    member_client = APIClient()
    member_client.force_authenticate(member)
    member_res = member_client.get(f"/api/orgs/{org.id}/tickets/{ticket.id}/")
    assert member_res.status_code == 200
    assert not any(key.startswith("ai_") for key in member_res.data)
