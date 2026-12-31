import pytest
from django.db import IntegrityError
from rest_framework.test import APIClient

from accounts.models import User
from organizations.models import Membership, Organization
from organizations.serializers import TeamStaffSerializer


def make_member(org, email, role):
    user = User.objects.create_user(email=email, password="x")
    membership = Membership.objects.create(user=user, organization=org, role=role)
    client = APIClient()
    client.force_authenticate(user)
    return client, membership


@pytest.fixture
def org(db):
    return Organization.objects.create(name="A", slug="a")


def test_owner_creates_team_and_duplicates_are_rejected(org):
    owner, _ = make_member(org, "o@test.com", "owner")
    url = f"/api/orgs/{org.id}/teams/"
    assert owner.post(url, {"name": "IT"}).status_code == 201
    assert owner.post(url, {"name": "it"}).status_code == 400


def test_only_owners_can_create_teams(org):
    agent, _ = make_member(org, "a@test.com", "agent")
    assert agent.post(f"/api/orgs/{org.id}/teams/", {"name": "IT"}).status_code == 403


def test_cannot_add_employee_or_outsider_to_team(org):
    owner, _ = make_member(org, "o@test.com", "owner")
    _, employee = make_member(org, "e@test.com", "member")
    other_org = Organization.objects.create(name="B", slug="b")
    _, outsider_agent = make_member(other_org, "b@test.com", "agent")

    team_id = owner.post(f"/api/orgs/{org.id}/teams/", {"name": "IT"}).data["id"]
    members_url = f"/api/orgs/{org.id}/teams/{team_id}/members/"

    assert owner.put(members_url, {"membership_ids": [employee.id]}).status_code == 400
    assert owner.put(members_url, {"membership_ids": [outsider_agent.id]}).status_code == 400


def test_employee_sees_team_names_without_members(org):
    owner, owner_m = make_member(org, "o@test.com", "owner")
    emp, _ = make_member(org, "e@test.com", "member")
    team_id = owner.post(f"/api/orgs/{org.id}/teams/", {"name": "IT"}).data["id"]
    owner.put(f"/api/orgs/{org.id}/teams/{team_id}/members/", {"membership_ids": [owner_m.id]})

    res = emp.get(f"/api/orgs/{org.id}/teams/")
    assert res.status_code == 200
    assert res.data == [{"id": team_id, "name": "IT"}]
    assert "members" not in res.data[0]


def test_other_company_owner_gets_403_on_team_urls(org):
    owner, _ = make_member(org, "o@test.com", "owner")
    team_id = owner.post(f"/api/orgs/{org.id}/teams/", {"name": "IT"}).data["id"]
    other_org = Organization.objects.create(name="B", slug="b")
    outsider, _ = make_member(other_org, "b@test.com", "owner")

    assert outsider.get(f"/api/orgs/{org.id}/teams/").status_code == 403
    assert outsider.post(f"/api/orgs/{org.id}/teams/", {"name": "HR"}).status_code == 403
    assert outsider.patch(f"/api/orgs/{org.id}/teams/{team_id}/", {"name": "X"}).status_code == 403
    assert outsider.put(
        f"/api/orgs/{org.id}/teams/{team_id}/members/", {"membership_ids": []}
    ).status_code == 403


def test_team_controls_agent_ticket_visibility(org):
    owner, _ = make_member(org, "o@test.com", "owner")
    agent, agent_m = make_member(org, "a@test.com", "agent")
    emp, _ = make_member(org, "e@test.com", "member")

    team_id = owner.post(f"/api/orgs/{org.id}/teams/", {"name": "IT"}).data["id"]
    ticket_id = emp.post(
        f"/api/orgs/{org.id}/tickets/",
        {"title": "VPN issue", "description": "Cannot connect", "team": team_id},
    ).data["id"]

    assert agent.get(f"/api/orgs/{org.id}/tickets/").data["results"] == []
    assert agent.get(f"/api/orgs/{org.id}/tickets/{ticket_id}/").status_code == 404

    assert (
        owner.put(
            f"/api/orgs/{org.id}/teams/{team_id}/members/",
            {"membership_ids": [agent_m.id]},
        ).status_code
        == 200
    )

    list_ids = [t["id"] for t in agent.get(f"/api/orgs/{org.id}/tickets/").data["results"]]
    assert list_ids == [ticket_id]
    assert agent.get(f"/api/orgs/{org.id}/tickets/{ticket_id}/").status_code == 200


def test_duplicate_team_race_returns_400(org, monkeypatch):
    owner, _ = make_member(org, "o@test.com", "owner")

    def raise_integrity(*args, **kwargs):
        raise IntegrityError("duplicate key value violates unique constraint")

    monkeypatch.setattr(TeamStaffSerializer, "save", raise_integrity)
    res = owner.post(f"/api/orgs/{org.id}/teams/", {"name": "IT"})
    assert res.status_code == 400
    assert res.data == {"name": ["A team with this name already exists."]}
