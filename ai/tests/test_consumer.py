import asyncio
import json
from types import SimpleNamespace

from app import consumer


class FakeProducer:
    def __init__(self):
        self.sent = []

    async def send_and_wait(self, topic, key, value):
        self.sent.append((topic, json.loads(value)))


EVENT = {
    "event_id": "evt-1",
    "type": "ticket.created",
    "data": {"ticket_id": 7, "org_id": 1, "title": "VPN", "description": "down"},
}
RESULT = {
    "ticket_id": 7,
    "org_id": 1,
    "category": "it",
    "priority": "high",
    "draft": "Restart it",
    "sources": ["vpn.md"],
    "needs_human": False,
}


def run(monkeypatch, *, seen=False, analyze=None, raw=None):
    producer = FakeProducer()
    marked = []

    async def fake_seen(event_id):
        return seen

    async def fake_mark(event_id):
        marked.append(event_id)

    async def fake_analyze(event):
        return RESULT

    monkeypatch.setattr(consumer, "already_processed", fake_seen)
    monkeypatch.setattr(consumer, "mark_processed", fake_mark)
    monkeypatch.setattr(consumer, "analyze", analyze or fake_analyze)
    monkeypatch.setattr(consumer, "RETRY_BASE_SECONDS", 0)
    message = SimpleNamespace(value=raw if raw is not None else json.dumps(EVENT).encode())
    asyncio.run(consumer.handle(message, producer))
    return producer, marked


def test_publishes_analysis(monkeypatch):
    producer, marked = run(monkeypatch)
    topic, payload = producer.sent[0]
    assert topic == "ticket.analyzed"
    assert payload["caused_by"] == "evt-1"
    assert payload["data"]["category"] == "it"
    assert marked == ["evt-1"]


def test_skips_duplicate_event(monkeypatch):
    producer, marked = run(monkeypatch, seen=True)
    assert producer.sent == []
    assert marked == []


def test_malformed_message_goes_to_dlq(monkeypatch):
    producer, marked = run(monkeypatch, raw=b"not json")
    assert len(producer.sent) == 1
    topic, payload = producer.sent[0]
    assert topic == "ticket.created.dlq"
    assert payload["error"] == "invalid message"
    assert marked == []


def test_failed_analysis_goes_to_dlq(monkeypatch):
    async def failing(event):
        raise RuntimeError("model down")

    producer, marked = run(monkeypatch, analyze=failing)
    assert len(producer.sent) == 1
    topic, payload = producer.sent[0]
    assert topic == "ticket.created.dlq"
    assert "model down" in payload["error"]
    assert marked == []
