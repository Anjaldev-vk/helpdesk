import asyncio
from types import SimpleNamespace

from app import agent
from app.routers import rag


def run_graph(monkeypatch, rows, answer):
    async def fake_retrieve(session, org_id, question):
        return rows

    class FakeTriage:
        async def ainvoke(self, messages):
            return agent.Triage(category="it", priority="high")

    class FakeAnswer:
        async def ainvoke(self, messages):
            return answer

    monkeypatch.setattr(agent, "retrieve", fake_retrieve)
    monkeypatch.setattr(agent, "get_triage_llm", lambda: FakeTriage())
    monkeypatch.setattr(agent, "get_llm", lambda: FakeAnswer())
    graph = agent.build_graph(session=None)
    return asyncio.run(
        graph.ainvoke({"org_id": 1, "title": "VPN down", "description": "Cannot connect"})
    )


VPN = [SimpleNamespace(filename="vpn.md", text="Restart the VPN client.")]


def test_drafts_when_documents_help(monkeypatch):
    answer = rag.Answer(found=True, answer="Restart the VPN client.", source_numbers=[1])
    state = run_graph(monkeypatch, VPN, answer)
    assert state["category"] == "it"
    assert state["needs_human"] is False
    assert state["sources"] == ["vpn.md"]


def test_escalates_without_documents(monkeypatch):
    state = run_graph(monkeypatch, [], None)
    assert state["needs_human"] is True
    assert state["draft"] == ""


def test_escalates_when_model_finds_no_answer(monkeypatch):
    answer = rag.Answer(found=False, answer="", source_numbers=[])
    state = run_graph(monkeypatch, VPN, answer)
    assert state["needs_human"] is True
