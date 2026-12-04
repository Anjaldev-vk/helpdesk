import pytest
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization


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