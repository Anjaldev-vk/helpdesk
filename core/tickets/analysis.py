import logging

from django.db import transaction
from django.utils import timezone

from events.models import ProcessedEvent

from .models import Ticket
from .realtime import notify

logger = logging.getLogger(__name__)

CATEGORIES = {"it", "hr", "finance", "other"}
PRIORITIES = {"low", "medium", "high"}


def apply_ticket_analyzed(event: dict) -> bool:
    """Store an AI result on its ticket. Returns False if the event was skipped."""
    # caused_by is the original ticket.created event, so it stays the same even
    # if the AI service re-sends the result with a new event_id
    dedupe_key = str(event.get("caused_by") or event["event_id"])
    data = event["data"]
    ticket_id, org_id = int(data["ticket_id"]), int(data["org_id"])
    category, priority = data["category"], data["priority"]
    if category not in CATEGORIES or priority not in PRIORITIES:
        raise ValueError("unknown category or priority")
    draft = str(data["draft"])[:10000]
    sources = [str(s) for s in data["sources"]][:10]
    needs_human = bool(data["needs_human"])

    with transaction.atomic():
        _, created = ProcessedEvent.objects.get_or_create(event_id=dedupe_key)
        if not created:
            return False
        updated = Ticket.objects.filter(id=ticket_id, organization_id=org_id).update(
            ai_category=category,
            ai_priority=priority,
            ai_draft=draft,
            ai_sources=sources,
            ai_needs_human=needs_human,
            ai_analyzed_at=timezone.now(),
        )
        if not updated:
            logger.warning("Analysis for unknown ticket %s (org %s)", ticket_id, org_id)
            return False
        transaction.on_commit(lambda: notify(org_id, ticket_id, "analyzed"))
    return True
