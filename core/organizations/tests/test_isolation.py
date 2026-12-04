import pytest
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization


@pytest.mark.django_db
def test_other_company_cannot_see_members():
    org_a = Organization.objects.create(name="A", slug="a")
    org_b = Organization.objects.create(name="B", slug="b")
    outsider = User.objects.create_user(email="b@test.com", password="x")
    Membership.objects.create(user=outsider, organization=org_b, role="owner")

    client = APIClient()
    client.force_authenticate(outsider)

    assert client.get(f"/api/orgs/{org_a.id}/members/").status_code == 403
    assert client.get(f"/api/orgs/{org_b.id}/members/").status_code == 200