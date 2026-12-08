import pytest
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization
from tickets import storage
from tickets.models import Attachment, Ticket


@pytest.fixture
def fake_s3(monkeypatch):
    monkeypatch.setattr(storage, "presigned_upload", lambda key, ct: f"https://s3.test/{key}")
    monkeypatch.setattr(storage, "presigned_download", lambda key, name: f"https://s3.test/{key}")
    sizes = {}
    monkeypatch.setattr(storage, "object_size", lambda key: sizes.get(key))
    monkeypatch.setattr(storage, "delete_object", lambda key: sizes.pop(key, None))
    return sizes


def make_member():
    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email="m@test.com", password="x")
    Membership.objects.create(user=user, organization=org, role="member")
    ticket = Ticket.objects.create(
        organization=org, created_by=user, title="Laptop", description="x"
    )
    client = APIClient()
    client.force_authenticate(user)
    return org, ticket, client


@pytest.mark.django_db
def test_upload_and_confirm(fake_s3):
    org, ticket, client = make_member()
    base = f"/api/orgs/{org.id}/tickets/{ticket.id}/attachments/"

    created = client.post(base, {"filename": "a.txt", "content_type": "text/plain", "size": 5})
    assert created.status_code == 201
    attachment = Attachment.objects.get()

    fake_s3[attachment.key] = 5  # pretend the browser uploaded it
    confirmed = client.post(f"{base}{attachment.id}/confirm/")
    assert confirmed.data["status"] == "uploaded"


@pytest.mark.django_db
def test_confirm_without_upload_returns_400(fake_s3):
    org, ticket, client = make_member()
    base = f"/api/orgs/{org.id}/tickets/{ticket.id}/attachments/"

    created = client.post(base, {"filename": "a.txt", "content_type": "text/plain", "size": 5})
    assert created.status_code == 201

    confirmed = client.post(f"{base}{created.data['id']}/confirm/")
    assert confirmed.status_code == 400


@pytest.mark.django_db
def test_oversized_attachment_is_rejected(fake_s3):
    org, ticket, client = make_member()
    base = f"/api/orgs/{org.id}/tickets/{ticket.id}/attachments/"

    created = client.post(
        base, {"filename": "big.pdf", "content_type": "application/pdf", "size": 20 * 1024 * 1024}
    )
    assert created.status_code == 400


@pytest.mark.django_db
def test_member_cannot_attach_to_another_users_ticket(fake_s3):
    org, ticket, _ = make_member()
    other = User.objects.create_user(email="other@test.com", password="x")
    Membership.objects.create(user=other, organization=org, role="member")
    other_client = APIClient()
    other_client.force_authenticate(other)

    response = other_client.post(
        f"/api/orgs/{org.id}/tickets/{ticket.id}/attachments/",
        {"filename": "a.txt", "content_type": "text/plain", "size": 5},
    )
    assert response.status_code == 404
