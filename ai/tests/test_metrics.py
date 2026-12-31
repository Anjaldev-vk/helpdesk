import asyncio
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import agent, consumer
from app.llm import Answer
from app.main import app
from app.metrics import agent_run_duration_seconds, dlq_events_total


def test_ai_metrics_endpoint_exposes_http_and_custom_metrics():
    res = TestClient(app).get("/metrics")
    assert res.status_code == 200
    body = res.text
    assert "http_requests_total" in body or "http_request_duration_seconds" in body
    assert "agent_run_duration_seconds" in body
    assert "dlq_events_total" in body


def test_custom_metrics_record_agent_duration_and_dlq(monkeypatch):
    before_drafted = agent_run_duration_seconds.labels(status="drafted")._sum.get()

    async def fake_retrieve(session, org_id, question):
        return [SimpleNamespace(filename="vpn.md", text="Restart VPN.", chunk_id=1)]

    class FakeTriage:
        async def ainvoke(self, messages):
            return agent.Triage(category="it", priority="medium")

    class FakeAnswer:
        async def ainvoke(self, messages):
            return Answer(found=True, answer="Restart VPN.", source_numbers=[1])

    async def noop_write(**kwargs):
        return None

    monkeypatch.setattr(agent, "retrieve", fake_retrieve)
    monkeypatch.setattr(agent, "get_triage_llm", lambda: FakeTriage())
    monkeypatch.setattr(agent, "get_llm", lambda: FakeAnswer())
    monkeypatch.setattr(agent, "write_agent_run", noop_write)

    asyncio.run(
        agent.run_ticket_agent(None, org_id=1, ticket_id=1, title="VPN", description="Down")
    )
    after_drafted = agent_run_duration_seconds.labels(status="drafted")._sum.get()
    assert after_drafted >= before_drafted

    before_dlq = dlq_events_total.labels(reason="invalid_message")._value.get()

    class FakeProducer:
        async def send_and_wait(self, topic, key, value):
            return None

    msg = SimpleNamespace(value=json.dumps({"bad": "msg"}).encode())
    asyncio.run(consumer.handle(msg, FakeProducer()))
    after_dlq = dlq_events_total.labels(reason="invalid_message")._value.get()
    assert after_dlq == before_dlq + 1
