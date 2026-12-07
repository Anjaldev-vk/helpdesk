import httpx
from fastapi.testclient import TestClient

from app import auth
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").status_code == 200


def test_only_members_get_access(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(
            200,
            json={"organizations": [{"id": 1, "name": "Acme", "role": "owner"}]},
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(auth.httpx, "get", fake_get)
    app.dependency_overrides[auth.get_current_user_id] = lambda: 7
    headers = {"Authorization": "Bearer test"}

    assert client.get("/orgs/1/access", headers=headers).status_code == 200
    assert client.get("/orgs/2/access", headers=headers).status_code == 403

    app.dependency_overrides.clear()


def test_django_401_returns_401(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(401, request=httpx.Request("GET", url))

    monkeypatch.setattr(auth.httpx, "get", fake_get)
    app.dependency_overrides[auth.get_current_user_id] = lambda: 7
    try:
        response = client.get("/orgs/1/access", headers={"Authorization": "Bearer test"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
