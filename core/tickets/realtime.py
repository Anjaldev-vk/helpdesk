import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)


def notify(org_id, ticket_id, kind, user_id=None):
    """Best-effort: a realtime failure must never break the main request."""
    message = {"type": "ticket.event", "kind": kind, "ticket_id": ticket_id}
    groups = [f"org-{org_id}-staff"]
    if user_id is not None:
        groups.append(f"org-{org_id}-user-{user_id}")
    try:
        layer = get_channel_layer()
        for group in groups:
            async_to_sync(layer.group_send)(group, message)
    except Exception:  # deliberate: notifications are optional
        logger.exception("Could not send realtime notification")
