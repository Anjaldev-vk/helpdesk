from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import User
from organizations.models import Organization
from tickets.models import Ticket
from tickets.tasks import flag_overdue_tickets


@pytest.mark.django_db
def test_overdue_tickets_are_flagged_once():
    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email="u@test.com", password="x")
    late = Ticket.objects.create(
        organization=org,
        created_by=user,
        title="Late",
        description="x",
        due_at=timezone.now() - timedelta(hours=1),
    )
    not_due = Ticket.objects.create(
        organization=org,
        created_by=user,
        title="On time",
        description="x",
        due_at=timezone.now() + timedelta(hours=4),
    )
    closed = Ticket.objects.create(
        organization=org,
        created_by=user,
        title="Already closed",
        description="x",
        status=Ticket.Status.CLOSED,
        due_at=timezone.now() - timedelta(hours=2),
    )

    assert flag_overdue_tickets() == 1

    late.refresh_from_db()
    not_due.refresh_from_db()
    closed.refresh_from_db()
    assert late.overdue_notified_at is not None
    assert not_due.overdue_notified_at is None
    assert closed.overdue_notified_at is None
    assert flag_overdue_tickets() == 0
