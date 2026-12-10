from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.auth import get_membership
from app.db import get_session
from app.llm import Answer
from app.main import app
from app.routers import rag


@pytest.mark.parametrize(
    "found, numbers, expected",
    [
        (True, [1], True),    # good answer with a source
        (False, [], False),   # model says it doesn't know
        (True, [9], False),   # model cites a source that doesn't exist
    ],
)
def test_ask(monkeypatch, found, numbers, expected):
    async def fake_retrieve(session, org_id, question):
        return [SimpleNamespace(filename="vpn.md", text="Restart the VPN.")]

    class FakeLLM:
        async def ainvoke(self, messages):
            return Answer(found=found, answer="Restart it.", source_numbers=numbers)

    monkeypatch.setattr(rag, "retrieve", fake_retrieve)
    monkeypatch.setattr(rag, "get_llm", lambda: FakeLLM())
    app.dependency_overrides[get_membership] = lambda: {"org_id": 1}
    app.dependency_overrides[get_session] = lambda: None
    try:
        response = TestClient(app).post("/orgs/1/ask", json={"question": "VPN down?"})
    finally:
        app.dependency_overrides.clear()

    assert response.json()["found"] is expected
