from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Invitation, Membership, Organization


@pytest.mark.django_db
def test_reused_or_expired_invite_returns_400():
    org = Organization.objects.create(name="A", slug="a")
    owner = User.objects.create_user(email="owner@test.com", password="x")
    Membership.objects.create(user=owner, organization=org, role="owner")

    owner_client = APIClient()
    owner_client.force_authenticate(owner)
    created = owner_client.post(
        f"/api/orgs/{org.id}/invitations/",
        {"email": "NewUser@Test.com", "role": "member"},
    )
    assert created.status_code == 201
    assert "token" not in created.data
    token = str(Invitation.objects.get(organization=org, email="newuser@test.com").token)

    anon = APIClient()
    first = anon.post(
        "/api/invitations/accept/",
        {"token": token, "password": "Str0ng-Pass-2026"},
    )
    assert first.status_code == 201

    reused = anon.post(
        "/api/invitations/accept/",
        {"token": token, "password": "Str0ng-Pass-2026"},
    )
    assert reused.status_code == 400

    expired = Invitation.objects.create(
        organization=org, email="late@test.com", role="member"
    )
    Invitation.objects.filter(pk=expired.pk).update(
        created_at=timezone.now() - timedelta(days=8)
    )
    expired_res = anon.post(
        "/api/invitations/accept/",
        {"token": str(expired.token), "password": "Str0ng-Pass-2026"},
    )
    assert expired_res.status_code == 400


@pytest.mark.django_db
def test_agent_cannot_create_invites():
    org = Organization.objects.create(name="A", slug="a")
    agent = User.objects.create_user(email="agent@test.com", password="x")
    Membership.objects.create(user=agent, organization=org, role="agent")

    client = APIClient()
    client.force_authenticate(agent)
    response = client.post(
        f"/api/orgs/{org.id}/invitations/",
        {"email": "someone@test.com", "role": "member"},
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_duplicate_and_existing_member_invites_rejected():
    org = Organization.objects.create(name="A", slug="a")
    owner = User.objects.create_user(email="owner@test.com", password="x")
    existing = User.objects.create_user(email="member@test.com", password="x")
    Membership.objects.create(user=owner, organization=org, role="owner")
    Membership.objects.create(user=existing, organization=org, role="member")

    client = APIClient()
    client.force_authenticate(owner)

    already_member = client.post(
        f"/api/orgs/{org.id}/invitations/",
        {"email": "Member@Test.com", "role": "agent"},
    )
    assert already_member.status_code == 400

    first = client.post(
        f"/api/orgs/{org.id}/invitations/",
        {"email": "pending@test.com", "role": "member"},
    )
    assert first.status_code == 201

    duplicate = client.post(
        f"/api/orgs/{org.id}/invitations/",
        {"email": "Pending@Test.com", "role": "member"},
    )
    assert duplicate.status_code == 400


@pytest.mark.django_db
def test_invite_queues_email(monkeypatch, django_capture_on_commit_callbacks):
    calls = []
    monkeypatch.setattr(
        "organizations.views.send_invitation_email.delay", lambda pk: calls.append(pk)
    )
    org = Organization.objects.create(name="A", slug="a")
    owner = User.objects.create_user(email="owner@test.com", password="x")
    Membership.objects.create(user=owner, organization=org, role="owner")

    client = APIClient()
    client.force_authenticate(owner)
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            f"/api/orgs/{org.id}/invitations/",
            {"email": "queued@test.com", "role": "member"},
        )
    assert response.status_code == 201
    assert "token" not in response.data
    assert len(calls) == 1
