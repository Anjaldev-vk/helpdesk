import logging

from celery import shared_task
from django.utils import timezone

from .models import Ticket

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
