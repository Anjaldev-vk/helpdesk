from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import User
from organizations.models import Membership, Organization, Team
from tickets.management.commands.seed_demo import (
    DEMO_ORG_NAME,
    DEMO_ORG_SLUG,
    DEMO_TICKETS,
    DEMO_USERS,
    seed_org_and_users,
)
from tickets.models import Ticket


@pytest.mark.django_db
def test_seed_demo_refuses_without_yes():
    with pytest.raises(CommandError, match="--yes"):
        call_command("seed_demo")


@pytest.mark.django_db
def test_seed_org_and_users_is_idempotent():
    org1, _, _ = seed_org_and_users()
    org2, _, _ = seed_org_and_users()

    assert org1.id == org2.id
    assert Organization.objects.filter(slug=DEMO_ORG_SLUG, name=DEMO_ORG_NAME).count() == 1
    assert User.objects.count() == len(DEMO_USERS)
    assert Membership.objects.filter(organization=org1).count() == len(DEMO_USERS)

    roles = {
        m.user.email: m.role
        for m in Membership.objects.select_related("user").filter(organization=org1)
    }
    assert roles == {
        "owner@acme.test": Membership.Role.OWNER,
        "agent_it@acme.test": Membership.Role.AGENT,
        "agent_hr@acme.test": Membership.Role.AGENT,
        "employee@acme.test": Membership.Role.MEMBER,
    }

    assert Team.objects.filter(organization=org1).count() == 2
    it_team = Team.objects.get(organization=org1, name="IT")
    hr_team = Team.objects.get(organization=org1, name="HR")
    assert list(it_team.members.values_list("user__email", flat=True)) == ["agent_it@acme.test"]
    assert list(hr_team.members.values_list("user__email", flat=True)) == ["agent_hr@acme.test"]


@pytest.mark.django_db
def test_seed_demo_api_is_idempotent_across_runs(tmp_path: Path):
    for name in ("vpn-setup.md", "leave-policy.md", "password-reset.md"):
        (tmp_path / name).write_text(f"# {name}\n\nSample guidance.\n", encoding="utf-8")

    uploaded_docs: list[str] = []
    created_tickets: dict[int, dict] = {}
    next_ticket_id = 1

    class FakeResponse:
        def __init__(self, status_code: int, data=None):
            self.status_code = status_code
            self._data = data
            self.text = ""

        def json(self):
            return self._data

    class FakeSession:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def post(self, url, **kwargs):
            nonlocal next_ticket_id
            if url.endswith("/api/auth/login/"):
                return FakeResponse(200, {"access": f"jwt-{kwargs['json']['email']}"})
            if url.endswith("/documents"):
                filename = kwargs["files"]["file"][0]
                uploaded_docs.append(filename)
                return FakeResponse(201, {"id": len(uploaded_docs), "filename": filename})
            if url.endswith("/tickets/"):
                payload = kwargs["json"]
                org_id = int(url.split("/orgs/")[1].split("/")[0])
                owner = User.objects.get(email="employee@acme.test")
                ticket = Ticket.objects.create(
                    organization_id=org_id,
                    created_by=owner,
                    title=payload["title"],
                    description=payload["description"],
                    priority=payload["priority"],
                    team_id=payload.get("team"),
                )
                created_tickets[ticket.id] = {"status": ticket.status}
                next_ticket_id += 1
                return FakeResponse(201, {"id": ticket.id, "status": ticket.status})
            if url.endswith("/comments/"):
                return FakeResponse(201, {"id": 1})
            raise AssertionError(f"Unexpected POST {url}")

        def get(self, url, **kwargs):
            if url.endswith("/documents"):
                return FakeResponse(200, [{"filename": name} for name in uploaded_docs])
            raise AssertionError(f"Unexpected GET {url}")

        def patch(self, url, **kwargs):
            ticket_id = int(url.rstrip("/").split("/")[-1])
            status = kwargs["json"].get("status")
            if status:
                Ticket.objects.filter(id=ticket_id).update(status=status)
                created_tickets[ticket_id]["status"] = status
            return FakeResponse(200, {"id": ticket_id, "status": status})

    with patch(
        "tickets.management.commands.seed_demo.requests.Session",
        return_value=FakeSession(),
    ):
        out1 = StringIO()
        call_command("seed_demo", "--yes", "--docs-dir", str(tmp_path), stdout=out1)
        out2 = StringIO()
        call_command("seed_demo", "--yes", "--docs-dir", str(tmp_path), stdout=out2)

    assert len(uploaded_docs) == 3
    assert Ticket.objects.count() == len(DEMO_TICKETS)
    assert "vpn-setup.md: uploaded" in out1.getvalue()
    assert "vpn-setup.md: already exists" in out2.getvalue()
