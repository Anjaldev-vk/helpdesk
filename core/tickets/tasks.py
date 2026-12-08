import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from . import storage
from .models import Attachment, Ticket

logger = logging.getLogger(__name__)


@shared_task
def flag_overdue_tickets():
    # One UPDATE statement, so concurrent runs can't flag a ticket twice
    count = Ticket.objects.filter(
        status__in=[Ticket.Status.OPEN, Ticket.Status.IN_PROGRESS],
        due_at__lt=timezone.now(),
        overdue_notified_at=None,
    ).update(overdue_notified_at=timezone.now())
    logger.info("Flagged %s overdue tickets", count)
    return count


@shared_task
def cleanup_stale_pending_attachments():
    cutoff = timezone.now() - timedelta(days=1)
    stale = list(
        Attachment.objects.filter(
            status=Attachment.Status.PENDING,
            created_at__lt=cutoff,
        )
    )
    deleted = 0
    for attachment in stale:
        storage.delete_object(attachment.key)
        attachment.delete()
        deleted += 1
    logger.info("Deleted %s stale pending attachments", deleted)
    return deleted
