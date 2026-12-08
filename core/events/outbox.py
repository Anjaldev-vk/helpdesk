import uuid

from django.db import transaction
from django.utils import timezone

from .models import OutboxEvent
from .tasks import publish_outbox_events


def record_event(topic, key, data):
    """Call this inside the same transaction that changes your data."""
    event_id = uuid.uuid4()
    OutboxEvent.objects.create(
        event_id=event_id,
        topic=topic,
        key=str(key),
        payload={
            "event_id": str(event_id),
            "type": topic,
            "occurred_at": timezone.now().isoformat(),
            "data": data,
        },
    )
    transaction.on_commit(publish_outbox_events.delay)
