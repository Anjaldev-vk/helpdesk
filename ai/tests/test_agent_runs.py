import asyncio
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import agent, agent_runs
from app.auth import bearer, get_membership
from app.llm import Answer
from app.main import app
from app.routers import agent_runs as agent_runs_router


class FakeDynamoTable:
    def __init__(self):
        self.items: list[dict] = []

    def put_item(self, Item):
        self.items.append(Item)

    def query(self, **kwargs):
        ordered = sorted(
            self.items,
            key=lambda i: i["run_id"],
            reverse=not kwargs.get("ScanIndexForward", True),
        )
        return {"Items": ordered}


def test_agent_run_logs_drafted_without_prompt_text(monkeypatch):
    fake_table = FakeDynamoTable()
    monkeypatch.setattr(agent_runs, "get_table", lambda: fake_table)
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    async def fake_retrieve(session, org_id, question):
        return [SimpleNamespace(filename="vpn.md", text="Restart VPN.", chunk_id=42)]

    class FakeTriage:
        async def ainvoke(self, messages):
            return agent.Triage(category="it", priority="high")

    class FakeAnswer:
        async def ainvoke(self, messages):
            return Answer(found=True, answer="Restart VPN.", source_numbers=[1])

    monkeypatch.setattr(agent, "retrieve", fake_retrieve)
    monkeypatch.setattr(agent, "get_triage_llm", lambda: FakeTriage())
    monkeypatch.setattr(agent, "get_llm", lambda: FakeAnswer())

    state = asyncio.run(
        agent.run_ticket_agent(
            session=None,
            org_id=1,
            ticket_id=99,
            title="Sensitive secret title",
            description="Private user body text",
        )
    )
    assert state["needs_human"] is False
    assert len(fake_table.items) == 1
    item = fake_table.items[0]
    assert item["org_id"] == 1
    assert item["ticket_id"] == 99
    assert item["status"] == "drafted"
    assert item["model"] == "gemini-3.5-flash-lite"
    assert isinstance(item["latency_ms"], int)
    assert item["expires_at"] > 0
    assert item["steps"][1]["chunk_ids"] == [42]
    serialized = str(item)
    assert "Sensitive secret title" not in serialized
    assert "Private user body text" not in serialized


def test_agent_run_logging_failure_never_breaks_agent(monkeypatch):
    class BrokenTable:
        def put_item(self, Item):
            raise RuntimeError("DynamoDB down")

    monkeypatch.setattr(agent_runs, "get_table", lambda: BrokenTable())

    async def fake_retrieve(session, org_id, question):
        return []

    class FakeTriage:
        async def ainvoke(self, messages):
            return agent.Triage(category="other", priority="low")

    monkeypatch.setattr(agent, "retrieve", fake_retrieve)
    monkeypatch.setattr(agent, "get_triage_llm", lambda: FakeTriage())

    state = asyncio.run(
        agent.run_ticket_agent(
            session=None, org_id=1, ticket_id=5, title="Hi", description="Help"
        )
    )
    assert state["needs_human"] is True


def test_list_agent_runs_enforces_staff_role_org_isolation_and_order(monkeypatch):
    rows = [
        {
            "org_id": 1,
            "run_id": "2026-12-31T01:00:00+00:00#a",
            "ticket_id": 7,
            "status": "escalated",
        },
        {
            "org_id": 2,
            "run_id": "2026-12-31T02:00:00+00:00#b",
            "ticket_id": 7,
            "status": "drafted",
        },
        {
            "org_id": 1,
            "run_id": "2026-12-31T03:00:00+00:00#c",
            "ticket_id": 7,
            "status": "drafted",
        },
    ]

    class QueryTable:
        def query(self, **kwargs):
            # Simulate org_id=1 filter + newest-first run_id sort + limit
            filtered = [r for r in rows if r["org_id"] == 1 and r["ticket_id"] == 7]
            ordered = sorted(filtered, key=lambda r: r["run_id"], reverse=True)
            return {"Items": ordered[: kwargs.get("Limit", 10)]}

    monkeypatch.setattr(agent_runs, "get_table", lambda: QueryTable())

    async def ok_ticket(org_id, ticket_id, token):
        return None

    monkeypatch.setattr(agent_runs_router, "verify_ticket_in_org", ok_ticket)
    app.dependency_overrides[bearer] = lambda: SimpleNamespace(credentials="tok")

    try:
        # Member is rejected
        app.dependency_overrides[get_membership] = lambda: {
            "user_id": 1,
            "org_id": 1,
            "role": "member",
        }
        assert TestClient(app).get("/orgs/1/tickets/7/agent-runs").status_code == 403

        # Agent gets org-1 runs newest-first with limit
        app.dependency_overrides[get_membership] = lambda: {
            "user_id": 2,
            "org_id": 1,
            "role": "agent",
        }
        res = TestClient(app).get("/orgs/1/tickets/7/agent-runs?limit=5")
        assert res.status_code == 200
        assert [r["run_id"] for r in res.json()] == [
            "2026-12-31T03:00:00+00:00#c",
            "2026-12-31T01:00:00+00:00#a",
        ]

        # Cross-org ticket verification returns 404
        async def missing_ticket(org_id, ticket_id, token):
            from fastapi import HTTPException

            raise HTTPException(404, "Ticket not found")

        monkeypatch.setattr(agent_runs_router, "verify_ticket_in_org", missing_ticket)
        assert TestClient(app).get("/orgs/1/tickets/999/agent-runs").status_code == 404
    finally:
        app.dependency_overrides.clear()
