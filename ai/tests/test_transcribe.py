import httpx
from fastapi.testclient import TestClient

from app.auth import get_membership
from app.main import app
from app.routers import transcribe as transcribe_router


def post_audio(data: bytes, content_type: str = "audio/webm", filename: str = "voice.webm"):
    app.dependency_overrides[get_membership] = lambda: {
        "user_id": 1,
        "org_id": 1,
        "role": "member",
    }
    try:
        return TestClient(app).post(
            "/orgs/1/transcribe",
            files={"file": (filename, data, content_type)},
        )
    finally:
        app.dependency_overrides.clear()


def test_transcribe_success(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            captured["timeout"] = kwargs.get("timeout")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, **kwargs):
            captured["url"] = url
            captured["headers"] = kwargs.get("headers")
            captured["data"] = kwargs.get("data")
            return httpx.Response(
                200,
                json={"text": " My VPN keeps dropping. "},
                request=httpx.Request("POST", url),
            )

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setattr(transcribe_router.httpx, "AsyncClient", FakeClient)

    res = post_audio(b"audio-bytes", content_type="audio/webm;codecs=opus")
    assert res.status_code == 200
    assert res.json() == {"text": "My VPN keeps dropping."}
    assert captured["url"] == transcribe_router.GROQ_URL
    assert captured["data"] == {"model": transcribe_router.WHISPER_MODEL}
    assert captured["headers"] == {"Authorization": "Bearer gsk_test_key"}
    assert captured["timeout"] == 30.0


def test_transcribe_rejects_oversized_file(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    oversized = b"x" * (transcribe_router.MAX_BYTES + 1)
    assert post_audio(oversized).status_code == 413


def test_transcribe_rejects_empty_file(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    assert post_audio(b"").status_code == 400


def test_transcribe_rejects_wrong_content_type(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    assert post_audio(b"hello", content_type="text/plain", filename="note.txt").status_code == 400


def test_transcribe_returns_503_when_key_missing(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    res = post_audio(b"audio-bytes")
    assert res.status_code == 503


def test_transcribe_returns_502_on_upstream_error(monkeypatch):
    class FailingClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, **kwargs):
            return httpx.Response(500, request=httpx.Request("POST", url))

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setattr(transcribe_router.httpx, "AsyncClient", FailingClient)

    assert post_audio(b"audio-bytes").status_code == 502
