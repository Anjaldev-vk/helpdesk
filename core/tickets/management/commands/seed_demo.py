from datetime import timedelta
from pathlib import Path

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from organizations.models import Membership, Organization, Team
from tickets.models import Ticket

DEMO_ORG_NAME = "Acme Corp"
DEMO_ORG_SLUG = "acme-corp"
# Clearly fake demo-only credential documented in README.md.
DEMO_PASSWORD = "DemoUserPass2026!"

DEMO_USERS = [
    ("owner@acme.test", Membership.Role.OWNER, None),
    ("agent_it@acme.test", Membership.Role.AGENT, "IT"),
    ("agent_hr@acme.test", Membership.Role.AGENT, "HR"),
    ("employee@acme.test", Membership.Role.MEMBER, None),
]

DEMO_TICKETS = [
    {
        "title": "Cannot connect to WireGuard VPN from home",
        "description": (
            "I imported my WireGuard config file from vpn.acme.test, but internal pages "
            "time out after toggling the tunnel active."
        ),
        "priority": Ticket.Priority.HIGH,
        "team": "IT",
        "creator": "employee@acme.test",
        "internal_note": "Checked VPN gateway logs: client handshake timed out on UDP 51820.",
    },
    {
        "title": "Laptop USB-C charger feels loose and sparks",
        "description": (
            "My 65W charger loses power whenever the cable moves and made a small spark "
            "this morning. Need a replacement charger urgently."
        ),
        "priority": Ticket.Priority.HIGH,
        "team": "IT",
        "creator": "employee@acme.test",
        "overdue": True,
    },
    {
        "title": "Request 3 days of annual leave next month",
        "description": (
            "I submitted three days of PTO in the HR portal for next month and need manager "
            "sign-off confirmed before booking travel."
        ),
        "priority": Ticket.Priority.LOW,
        "team": "HR",
        "creator": "employee@acme.test",
    },
    {
        "title": "Password reset loop on SSO login",
        "description": (
            "After resetting my passphrase on sso.acme.test, the login page kept redirecting "
            "back to the reset prompt."
        ),
        "priority": Ticket.Priority.MEDIUM,
        "team": "IT",
        "creator": "employee@acme.test",
        "assignee": "agent_it@acme.test",
        "resolve_comment": "Cleared stale SSO session cookies and verified login now succeeds.",
        "resolved": True,
    },
    {
        "title": "Update emergency contact and bank details",
        "description": (
            "I moved apartments last week and need HR to verify my updated bank routing "
            "and emergency phone number before payroll."
        ),
        "priority": Ticket.Priority.LOW,
        "team": "HR",
        "creator": "employee@acme.test",
        "assignee": "agent_hr@acme.test",
        "in_progress": True,
    },
    {
        "title": "New starter onboarding desk and monitor",
        "description": (
            "A new product designer starts Monday. Please coordinate desk setup, badge "
            "provisioning, and dual-monitor delivery."
        ),
        "priority": Ticket.Priority.MEDIUM,
        "team": None,
        "creator": "owner@acme.test",
    },
    {
        "title": "Export quarterly travel expense receipts",
        "description": (
            "Where can I download a single PDF bundle of approved travel receipts for "
            "last quarter's audit?"
        ),
        "priority": Ticket.Priority.MEDIUM,
        "team": None,
        "creator": "employee@acme.test",
    },
]


@transaction.atomic
def seed_org_and_users():
    """Idempotently create the demo organization, users, memberships, and teams."""
    User = get_user_model()
    org, _ = Organization.objects.get_or_create(
        slug=DEMO_ORG_SLUG,
        defaults={"name": DEMO_ORG_NAME},
    )

    memberships = {}
    for email, role, _ in DEMO_USERS:
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            user = User.objects.create_user(email=email, password=DEMO_PASSWORD)
        membership, _ = Membership.objects.get_or_create(
            user=user,
            organization=org,
            defaults={"role": role},
        )
        memberships[email] = membership

    teams = {}
    for team_name in ("IT", "HR"):
        team, _ = Team.objects.get_or_create(organization=org, name=team_name)
        teams[team_name] = team

    for email, _, team_name in DEMO_USERS:
        if team_name:
            teams[team_name].members.add(memberships[email])

    return org, memberships, teams


def default_docs_dir() -> Path:
    return Path(settings.BASE_DIR).parent / "demo" / "docs"


class Command(BaseCommand):
    help = "Seed Acme Corp demo users, teams, sample AI documents, and API tickets."

    def add_arguments(self, parser):
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Required confirmation flag to seed demo data.",
        )
        parser.add_argument(
            "--base-url",
            default="http://localhost:8080",
            help="Base URL of the running DeskPilot stack (default: http://localhost:8080).",
        )
        parser.add_argument(
            "--docs-dir",
            default=None,
            help="Directory of sample .md documents (default: <repo>/demo/docs).",
        )

    def _login(self, session: requests.Session, base_url: str, email: str) -> str:
        resp = session.post(
            f"{base_url}/api/auth/login/",
            json={"email": email, "password": DEMO_PASSWORD},
            timeout=15,
        )
        if resp.status_code != 200:
            raise CommandError(
                f"Login failed for {email} at {base_url}/api/auth/login/ "
                f"({resp.status_code}): {resp.text}"
            )
        return resp.json()["access"]

    def _auth_headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def _seed_documents(
        self,
        session: requests.Session,
        base_url: str,
        org_id: int,
        owner_token: str,
        docs_dir: Path,
    ) -> list[tuple[str, str]]:
        if not docs_dir.is_dir():
            raise CommandError(f"Demo docs directory not found: {docs_dir}")

        files = sorted(docs_dir.glob("*.md"))
        if not files:
            raise CommandError(f"No markdown files found in {docs_dir}")

        list_resp = session.get(
            f"{base_url}/ai/orgs/{org_id}/documents",
            headers=self._auth_headers(owner_token),
            timeout=30,
        )
        if list_resp.status_code != 200:
            raise CommandError(
                f"Could not list AI documents ({list_resp.status_code}): {list_resp.text}"
            )
        existing = {doc["filename"] for doc in list_resp.json()}

        results: list[tuple[str, str]] = []
        for path in files:
            if path.name in existing:
                results.append((path.name, "already exists"))
                continue
            with path.open("rb") as handle:
                upload_resp = session.post(
                    f"{base_url}/ai/orgs/{org_id}/documents",
                    headers=self._auth_headers(owner_token),
                    files={"file": (path.name, handle, "text/markdown")},
                    timeout=120,
                )
            if upload_resp.status_code not in (200, 201):
                raise CommandError(
                    f"Failed uploading {path.name} ({upload_resp.status_code}): {upload_resp.text}"
                )
            results.append((path.name, "uploaded"))
        return results

    def _seed_tickets(
        self,
        session: requests.Session,
        base_url: str,
        org: Organization,
        memberships: dict[str, Membership],
        teams: dict[str, Team],
        tokens: dict[str, str],
    ) -> list[tuple[int, str, str, str, str]]:
        summary: list[tuple[int, str, str, str, str]] = []
        now = timezone.now()

        for spec in DEMO_TICKETS:
            existing = Ticket.objects.filter(organization=org, title=spec["title"]).first()
            if existing is not None:
                team_label = existing.team.name if existing.team else "No team"
                summary.append(
                    (existing.id, existing.title, existing.priority, existing.status, team_label)
                )
                continue

            creator_token = tokens[spec["creator"]]
            payload: dict[str, object] = {
                "title": spec["title"],
                "description": spec["description"],
                "priority": spec["priority"],
            }
            if spec["team"] is not None:
                payload["team"] = teams[spec["team"]].id

            create_resp = session.post(
                f"{base_url}/api/orgs/{org.id}/tickets/",
                headers=self._auth_headers(creator_token),
                json=payload,
                timeout=15,
            )
            if create_resp.status_code != 201:
                raise CommandError(
                    f"Failed creating ticket {spec['title']!r} "
                    f"({create_resp.status_code}): {create_resp.text}"
                )
            ticket_data = create_resp.json()
            ticket_id = ticket_data["id"]
            status = ticket_data["status"]

            if spec.get("overdue"):
                Ticket.objects.filter(id=ticket_id).update(due_at=now - timedelta(hours=6))

            if spec.get("internal_note"):
                note_resp = session.post(
                    f"{base_url}/api/orgs/{org.id}/tickets/{ticket_id}/comments/",
                    headers=self._auth_headers(tokens["agent_it@acme.test"]),
                    json={"body": spec["internal_note"], "is_internal": True},
                    timeout=15,
                )
                if note_resp.status_code != 201:
                    raise CommandError(
                        f"Failed adding internal note on ticket {ticket_id} "
                        f"({note_resp.status_code}): {note_resp.text}"
                    )

            assignee_email = spec.get("assignee")
            if assignee_email or spec.get("in_progress") or spec.get("resolved"):
                staff_token = tokens[assignee_email or "owner@acme.test"]
                patch_one: dict[str, object] = {"status": Ticket.Status.IN_PROGRESS}
                if assignee_email:
                    patch_one["assignee"] = memberships[assignee_email].id
                p1 = session.patch(
                    f"{base_url}/api/orgs/{org.id}/tickets/{ticket_id}/",
                    headers=self._auth_headers(staff_token),
                    json=patch_one,
                    timeout=15,
                )
                if p1.status_code != 200:
                    raise CommandError(
                        f"Failed moving ticket {ticket_id} to in_progress "
                        f"({p1.status_code}): {p1.text}"
                    )
                status = p1.json()["status"]

            if spec.get("resolve_comment"):
                staff_token = tokens[assignee_email or "owner@acme.test"]
                c_resp = session.post(
                    f"{base_url}/api/orgs/{org.id}/tickets/{ticket_id}/comments/",
                    headers=self._auth_headers(staff_token),
                    json={"body": spec["resolve_comment"], "is_internal": False},
                    timeout=15,
                )
                if c_resp.status_code != 201:
                    raise CommandError(
                        f"Failed commenting on ticket {ticket_id} "
                        f"({c_resp.status_code}): {c_resp.text}"
                    )

            if spec.get("resolved"):
                staff_token = tokens[assignee_email or "owner@acme.test"]
                p2 = session.patch(
                    f"{base_url}/api/orgs/{org.id}/tickets/{ticket_id}/",
                    headers=self._auth_headers(staff_token),
                    json={"status": Ticket.Status.RESOLVED},
                    timeout=15,
                )
                if p2.status_code != 200:
                    raise CommandError(
                        f"Failed resolving ticket {ticket_id} ({p2.status_code}): {p2.text}"
                    )
                status = p2.json()["status"]

            team_label = spec["team"] or "No team"
            summary.append((ticket_id, spec["title"], spec["priority"], status, team_label))

        return summary

    def handle(self, *args, **options):
        if not options["yes"]:
            raise CommandError("Refusing to seed demo data without --yes.")

        base_url = options["base_url"].rstrip("/")
        docs_dir = Path(options["docs_dir"]) if options["docs_dir"] else default_docs_dir()

        org, memberships, teams = seed_org_and_users()

        with requests.Session() as session:
            tokens = {
                email: self._login(session, base_url, email)
                for email, _, _ in DEMO_USERS
            }
            doc_results = self._seed_documents(
                session, base_url, org.id, tokens["owner@acme.test"], docs_dir
            )
            ticket_results = self._seed_tickets(
                session, base_url, org, memberships, teams, tokens
            )

        self.stdout.write(f"Seeded {org.name} (org_id={org.id}) against {base_url}")
        self.stdout.write("Demo accounts (demo-only password: " + DEMO_PASSWORD + "):")
        for email, role, team_name in DEMO_USERS:
            team_info = f", team={team_name}" if team_name else ""
            self.stdout.write(f"  - {email} ({role}{team_info})")

        self.stdout.write("Sample documents:")
        for filename, state in doc_results:
            self.stdout.write(f"  - {filename}: {state}")

        self.stdout.write("Tickets:")
        for tid, title, priority, status, team_label in ticket_results:
            self.stdout.write(f"  - #{tid} [{status}/{priority}/{team_label}] {title}")
