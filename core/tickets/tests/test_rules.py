import pytest
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization
from tickets.models import Comment, Ticket


def make_client(org, email, role):
    user = User.objects.create_user(email=email, password="x")
    Membership.objects.create(user=user, organization=org, role=role)
    client = APIClient()
    client.force_authenticate(user)
    return client, user


@pytest.mark.django_db
def test_open_ticket_cannot_jump_to_resolved():
    org = Organization.objects.create(name="A", slug="a")
    client, user = make_client(org, "agent@test.com", "agent")
    ticket = Ticket.objects.create(
        organization=org, created_by=user, title="VPN", description="Not connecting"
    )

    response = client.patch(
        f"/api/orgs/{org.id}/tickets/{ticket.id}/", {"status": "resolved"}
    )

    assert response.status_code == 400

@pytest.mark.django_db
def test_member_cannot_see_internal_comment():
    # Setup: a company and an employee
    org = Organization.objects.create(name="A", slug="a")
    client, user = make_client(org, "member@test.com", "member")

    # The employee has a ticket
    ticket = Ticket.objects.create(
        organization=org, created_by=user, title="Laptop", description="Won't start"
    )

    # One normal reply and one private note
    # (the author doesn't matter for this test, so we reuse the employee)
    Comment.objects.create(ticket=ticket, author=user, body="Visible")
    Comment.objects.create(ticket=ticket, author=user, body="Secret", is_internal=True)

    # The employee asks for the comments
    response = client.get(f"/api/orgs/{org.id}/tickets/{ticket.id}/comments/")

    # Only the normal reply should come back
    assert response.status_code == 200
    assert [c["body"] for c in response.data] == ["Visible"]

@pytest.mark.django_db
def test_search_tickets():
    org = Organization.objects.create(name="A", slug="a")
    client, user = make_client(org, "m@test.com", "member")
    for title in ["Laptop broken", "Salary question"]:
        Ticket.objects.create(organization=org, created_by=user, title=title, description="Help")

    response = client.get(f"/api/orgs/{org.id}/tickets/?search=laptop")

    assert [t["title"] for t in response.data["results"]] == ["Laptop broken"]