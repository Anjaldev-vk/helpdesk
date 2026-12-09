import pytest

from accounts.models import User
from organizations.models import Organization
from tickets.analysis import apply_ticket_analyzed
from tickets.models import Ticket


@pytest.fixture
def ticket(db):
    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email="u@test.com", password="x")
    return Ticket.objects.create(organization=org, created_by=user, title="VPN", description="down")


def make_event(ticket, event_id="e1", caused_by="c1", **overrides):
    data = {
        "ticket_id": ticket.id,
        "org_id": ticket.organization_id,
        "category": "it",
        "priority": "high",
        "draft": "Restart it.",
        "sources": ["vpn.md"],
        "needs_human": False,
    }
    data.update(overrides)
    return {"event_id": event_id, "caused_by": caused_by, "data": data}


def test_result_is_stored_on_the_ticket(ticket):
    assert apply_ticket_analyzed(make_event(ticket)) is True
    ticket.refresh_from_db()
    assert ticket.ai_category == "it"
    assert ticket.ai_sources == ["vpn.md"]
    assert ticket.priority == "medium"  # the real priority is not changed


def test_same_caused_by_with_new_event_id_is_skipped(ticket):
    assert apply_ticket_analyzed(make_event(ticket, event_id="e1", caused_by="c1")) is True
    assert apply_ticket_analyzed(make_event(ticket, event_id="e2", caused_by="c1")) is False


def test_mismatched_org_id_changes_nothing(ticket):
    other_org = Organization.objects.create(name="B", slug="b")
    assert apply_ticket_analyzed(make_event(ticket, org_id=other_org.id)) is False
    ticket.refresh_from_db()
    assert ticket.ai_category == ""
    assert ticket.ai_analyzed_at is None


def test_unknown_category_raises_and_leaves_ticket_unchanged(ticket):
    with pytest.raises(ValueError):
        apply_ticket_analyzed(make_event(ticket, category="banana"))
    ticket.refresh_from_db()
    assert ticket.ai_category == ""
    assert ticket.ai_analyzed_at is None
