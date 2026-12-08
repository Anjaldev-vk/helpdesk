import pytest

from events import tasks
from events.models import OutboxEvent
from events.outbox import record_event


class FakeProducer:
    def __init__(self, fail=False):
        self.fail = fail
        self.sent = []
        self.pending = []

    def produce(self, topic, key, value, on_delivery):
        self.pending.append((topic, key, value, on_delivery))

    def flush(self, timeout):
        for topic, key, value, callback in self.pending:
            if self.fail:
                callback("broker down", None)
            else:
                self.sent.append((topic, key, value))
                callback(None, None)
        self.pending.clear()


@pytest.mark.django_db
def test_publish_marks_events_as_published(monkeypatch):
    producer = FakeProducer()
    monkeypatch.setattr(tasks, "get_producer", lambda: producer)
    record_event("ticket.created", 1, {"ticket_id": 1})

    assert tasks.publish_outbox_events() == 1
    assert OutboxEvent.objects.get().published_at is not None
    assert producer.sent[0][0] == "ticket.created"


@pytest.mark.django_db
def test_failed_publish_leaves_event_unpublished(monkeypatch):
    producer = FakeProducer(fail=True)
    monkeypatch.setattr(tasks, "get_producer", lambda: producer)
    record_event("ticket.created", 1, {"ticket_id": 1})

    assert tasks.publish_outbox_events() == 0
    assert OutboxEvent.objects.get().published_at is None


@pytest.mark.django_db
def test_publish_twice_sends_event_only_once(monkeypatch):
    producer = FakeProducer()
    monkeypatch.setattr(tasks, "get_producer", lambda: producer)
    record_event("ticket.created", 1, {"ticket_id": 1})

    assert tasks.publish_outbox_events() == 1
    assert tasks.publish_outbox_events() == 0
    assert len(producer.sent) == 1
