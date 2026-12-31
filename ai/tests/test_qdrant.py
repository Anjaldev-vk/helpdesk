import asyncio
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from qdrant_client import AsyncQdrantClient

from app.auth import get_membership
from app.db import get_session
from app.main import app
from app.routers import documents as documents_router
from app.vector_store import VECTOR_SIZE, ChunkRecord, QdrantStore


def _vec(first: float, second: float = 0.0) -> list[float]:
    return [first, second] + [0.0] * (VECTOR_SIZE - 2)


def test_qdrant_search_isolates_by_org_id():
    async def run():
        client = AsyncQdrantClient(":memory:")
        store = QdrantStore(client)
        try:
            await store.upsert_chunks([
                ChunkRecord(
                    id=1,
                    org_id=1,
                    document_id=10,
                    filename="org1.md",
                    text="Org 1 secret",
                    embedding=_vec(1.0),
                ),
                ChunkRecord(
                    id=2,
                    org_id=2,
                    document_id=20,
                    filename="org2.md",
                    text="Org 2 secret",
                    embedding=_vec(1.0),
                ),
            ])
            hits = await store.search(org_id=1, vector=_vec(1.0), limit=5)
            assert [(h.filename, h.text) for h in hits] == [("org1.md", "Org 1 secret")]
        finally:
            await store.close()

    asyncio.run(run())


def test_qdrant_delete_document_removes_only_matching_org_doc():
    async def run():
        client = AsyncQdrantClient(":memory:")
        store = QdrantStore(client)
        try:
            await store.upsert_chunks([
                ChunkRecord(1, 1, 10, "a.md", "Org 1 doc 10", _vec(1.0)),
                ChunkRecord(2, 1, 11, "b.md", "Org 1 doc 11", _vec(0.9, 0.1)),
                ChunkRecord(3, 2, 10, "other.md", "Org 2 doc 10", _vec(1.0)),
            ])
            await store.delete_document(org_id=1, document_id=10)

            org1_hits = await store.search(org_id=1, vector=_vec(1.0), limit=5)
            org2_hits = await store.search(org_id=2, vector=_vec(1.0), limit=5)
            assert [h.text for h in org1_hits] == ["Org 1 doc 11"]
            assert [h.text for h in org2_hits] == ["Org 2 doc 10"]
        finally:
            await store.close()

    asyncio.run(run())


def test_qdrant_upsert_is_idempotent_by_chunk_id():
    async def run():
        client = AsyncQdrantClient(":memory:")
        store = QdrantStore(client)
        try:
            await store.upsert_chunks([ChunkRecord(7, 1, 10, "vpn.md", "v1", _vec(1.0))])
            await store.upsert_chunks([ChunkRecord(7, 1, 10, "vpn.md", "v2", _vec(1.0))])

            count = await client.count(store.collection_name)
            assert count.count == 1
            hits = await store.search(org_id=1, vector=_vec(1.0), limit=5)
            assert [h.text for h in hits] == ["v2"]
        finally:
            await store.close()

    asyncio.run(run())


def test_qdrant_creates_collection_and_org_id_index():
    async def run():
        fake_client = SimpleNamespace(
            collection_exists=AsyncMock(return_value=False),
            create_collection=AsyncMock(),
            create_payload_index=AsyncMock(),
            close=AsyncMock(),
        )
        store = QdrantStore(fake_client)  # type: ignore[arg-type]
        await store.ensure_collection()

        fake_client.create_collection.assert_awaited_once()
        vectors_config = fake_client.create_collection.call_args.kwargs["vectors_config"]
        assert vectors_config.size == VECTOR_SIZE
        fake_client.create_payload_index.assert_awaited_once()
        assert fake_client.create_payload_index.call_args.kwargs["field_name"] == "org_id"

    asyncio.run(run())


def test_upload_still_succeeds_when_qdrant_is_down(monkeypatch):
    class FakeSession:
        def __init__(self):
            self.added = []
            self.committed = False

        def add(self, obj):
            self.added.append(obj)

        def add_all(self, objs):
            self.added.extend(objs)

        async def flush(self):
            for idx, obj in enumerate(self.added, 1):
                if getattr(obj, "id", None) is None:
                    obj.id = idx

        async def commit(self):
            self.committed = True

        async def refresh(self, obj):
            from datetime import UTC, datetime

            obj.created_at = datetime.now(UTC)

    class DownQdrant:
        async def upsert_chunks(self, chunks):
            raise ConnectionError("Qdrant down")

        async def close(self):
            return None

    fake_session = FakeSession()
    monkeypatch.setattr(documents_router, "embed_passages", lambda pieces: [_vec(1.0)])
    monkeypatch.setattr(documents_router, "qdrant_enabled", lambda: True)
    monkeypatch.setattr(documents_router, "get_qdrant_store", lambda: DownQdrant())

    app.dependency_overrides[get_membership] = lambda: {
        "user_id": 1,
        "org_id": 1,
        "role": "owner",
    }
    app.dependency_overrides[get_session] = lambda: fake_session
    try:
        res = TestClient(app).post(
            "/orgs/1/documents",
            files={"file": ("vpn.md", BytesIO(b"Restart the VPN client."), "text/markdown")},
        )
    finally:
        app.dependency_overrides.clear()

    assert res.status_code == 201
    assert fake_session.committed is True


def test_retrieve_drops_qdrant_hits_deleted_from_postgres(monkeypatch):
    from app.routers import search as search_router

    async def run():
        client = AsyncQdrantClient(":memory:")
        store = QdrantStore(client)
        try:
            await store.upsert_chunks([
                ChunkRecord(10, 1, 100, "deleted.md", "Stale deleted text", _vec(1.0)),
                ChunkRecord(11, 1, 101, "live.md", "Active doc text", _vec(0.9, 0.1)),
            ])

            class FakeSession:
                async def scalars(self, stmt):
                    return [11]  # only chunk 11 still exists in Postgres

            monkeypatch.setattr(search_router, "embed_query", lambda q: _vec(1.0))
            monkeypatch.setattr(search_router, "get_shared_qdrant_store", lambda: store)
            monkeypatch.setattr(search_router, "get_vector_store", lambda s, backend=None: store)

            hits = await search_router.retrieve(
                FakeSession(), org_id=1, question="active?", limit=3, backend="qdrant"
            )
            assert [(h.chunk_id, h.filename) for h in hits] == [(11, "live.md")]
        finally:
            await store.close()

    asyncio.run(run())
