from datetime import timedelta

import pytest
from django.utils import timezone

from accounts.models import User
from organizations.models import Organization
from tickets import storage
from tickets.models import Attachment, Ticket
from tickets.tasks import cleanup_stale_pending_attachments, flag_overdue_tickets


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


@pytest.mark.django_db
def test_cleanup_stale_pending_attachments(monkeypatch):
    deleted_keys = []
    monkeypatch.setattr(storage, "delete_object", lambda key: deleted_keys.append(key))

    org = Organization.objects.create(name="A", slug="a")
    user = User.objects.create_user(email="u@test.com", password="x")
    ticket = Ticket.objects.create(
        organization=org, created_by=user, title="T", description="x"
    )
    stale_pending = Attachment.objects.create(
        ticket=ticket, uploaded_by=user, filename="old.txt",
        content_type="text/plain", size=5, key="k/old",
    )
    fresh_pending = Attachment.objects.create(
        ticket=ticket, uploaded_by=user, filename="new.txt",
        content_type="text/plain", size=5, key="k/new",
    )
    old_uploaded = Attachment.objects.create(
        ticket=ticket, uploaded_by=user, filename="done.txt",
        content_type="text/plain", size=5, key="k/done",
        status=Attachment.Status.UPLOADED,
    )
    old_time = timezone.now() - timedelta(days=2)
    Attachment.objects.filter(pk__in=[stale_pending.pk, old_uploaded.pk]).update(
        created_at=old_time
    )

    assert cleanup_stale_pending_attachments() == 1
    assert deleted_keys == ["k/old"]
    assert not Attachment.objects.filter(pk=stale_pending.pk).exists()
    assert Attachment.objects.filter(pk=fresh_pending.pk).exists()
    assert Attachment.objects.filter(pk=old_uploaded.pk).exists()
