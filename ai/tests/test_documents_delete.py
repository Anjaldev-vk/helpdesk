from fastapi.testclient import TestClient

from app.auth import get_membership
from app.db import get_session
from app.main import app


class FakeSession:
    async def scalar(self, statement):
        return None  # "no such document"


def call(role):
    app.dependency_overrides[get_membership] = lambda: {"user_id": 1, "org_id": 1, "role": role}
    app.dependency_overrides[get_session] = lambda: FakeSession()
    try:
        return TestClient(app).delete("/orgs/1/documents/5")
    finally:
        app.dependency_overrides.clear()


def test_member_cannot_delete_documents():
    assert call("member").status_code == 403


def test_deleting_a_missing_document_returns_404():
    assert call("agent").status_code == 404
