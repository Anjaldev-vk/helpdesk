import logging
import os
from dataclasses import dataclass
from typing import Protocol

from qdrant_client import AsyncQdrantClient, models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import QDRANT_URL, VECTOR_STORE
from app.models import Chunk, Document

VECTOR_SIZE = 384
COLLECTION_NAME = "chunks"
logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ChunkRecord:
    id: int
    org_id: int
    document_id: int
    filename: str
    text: str
    embedding: list[float]


@dataclass(slots=True)
class SearchHit:
    filename: str
    text: str
    score: float
    chunk_id: int | None = None


class VectorStore(Protocol):
    async def upsert_chunks(self, chunks: list[ChunkRecord]) -> None: ...

    async def search(
        self, org_id: int, vector: list[float], limit: int = 3
    ) -> list[SearchHit]: ...

    async def delete_document(self, org_id: int, document_id: int) -> None: ...

    async def close(self) -> None: ...


class PgVectorStore:
    """pgvector-backed vector store using the shared AsyncSession."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_chunks(self, chunks: list[ChunkRecord]) -> None:
        self.session.add_all([
            Chunk(
                id=c.id,
                document_id=c.document_id,
                org_id=c.org_id,
                text=c.text,
                embedding=c.embedding,
            )
            for c in chunks
        ])

    async def search(
        self, org_id: int, vector: list[float], limit: int = 3
    ) -> list[SearchHit]:
        distance = Chunk.embedding.cosine_distance(vector)
        rows = await self.session.execute(
            select(Chunk.text, Document.filename, distance.label("distance"))
            .join(Document, Document.id == Chunk.document_id)
            .where(Chunk.org_id == org_id)
            .order_by(distance)
            .limit(limit)
        )
        return [
            SearchHit(
                filename=row.filename,
                text=row.text,
                score=round(1 - float(row.distance), 3),
            )
            for row in rows.all()
        ]

    async def delete_document(self, org_id: int, document_id: int) -> None:
        document = await self.session.scalar(
            select(Document).where(Document.id == document_id, Document.org_id == org_id)
        )
        if document is not None:
            await self.session.delete(document)

    async def close(self) -> None:
        return None


class QdrantStore:
    """Qdrant-backed async vector store with mandatory org_id tenant filtering."""

    def __init__(
        self,
        client: AsyncQdrantClient,
        collection_name: str = COLLECTION_NAME,
    ):
        self.client = client
        self.collection_name = collection_name
        self._ready = False

    async def ensure_collection(self) -> None:
        if self._ready:
            return
        if not await self.client.collection_exists(self.collection_name):
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=VECTOR_SIZE,
                    distance=models.Distance.COSINE,
                ),
            )
        await self.client.create_payload_index(
            collection_name=self.collection_name,
            field_name="org_id",
            field_schema=models.PayloadSchemaType.INTEGER,
        )
        self._ready = True

    async def upsert_chunks(self, chunks: list[ChunkRecord]) -> None:
        if not chunks:
            return
        await self.ensure_collection()
        points = [
            models.PointStruct(
                id=chunk.id,
                vector=chunk.embedding,
                payload={
                    "org_id": chunk.org_id,
                    "document_id": chunk.document_id,
                    "chunk_id": chunk.id,
                    "filename": chunk.filename,
                    "text": chunk.text,
                },
            )
            for chunk in chunks
        ]
        await self.client.upsert(collection_name=self.collection_name, points=points)

    async def search(
        self, org_id: int, vector: list[float], limit: int = 3
    ) -> list[SearchHit]:
        await self.ensure_collection()
        response = await self.client.query_points(
            collection_name=self.collection_name,
            query=vector,
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="org_id", match=models.MatchValue(value=org_id)
                    )
                ]
            ),
            limit=limit,
            with_payload=True,
        )
        hits: list[SearchHit] = []
        for point in response.points:
            payload = point.payload or {}
            raw_chunk_id = payload.get("chunk_id")
            hits.append(
                SearchHit(
                    filename=str(payload.get("filename", "")),
                    text=str(payload.get("text", "")),
                    score=round(float(point.score), 3),
                    chunk_id=int(raw_chunk_id) if raw_chunk_id is not None else None,
                )
            )
        return hits

    async def delete_document(self, org_id: int, document_id: int) -> None:
        await self.ensure_collection()
        await self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="org_id", match=models.MatchValue(value=org_id)
                        ),
                        models.FieldCondition(
                            key="document_id", match=models.MatchValue(value=document_id)
                        ),
                    ]
                )
            ),
        )

    async def close(self) -> None:
        await self.client.close()


_shared_qdrant_store: QdrantStore | None = None


def qdrant_enabled() -> bool:
    return bool(os.getenv("QDRANT_URL", QDRANT_URL)) or (
        (os.getenv("VECTOR_STORE") or VECTOR_STORE).lower() == "qdrant"
    )


def get_qdrant_store() -> QdrantStore:
    url = os.getenv("QDRANT_URL", QDRANT_URL) or "http://127.0.0.1:6333"
    return QdrantStore(AsyncQdrantClient(url=url))


async def init_qdrant_store() -> QdrantStore | None:
    global _shared_qdrant_store
    if not qdrant_enabled():
        return None
    if _shared_qdrant_store is None:
        store = get_qdrant_store()
        try:
            await store.ensure_collection()
        except Exception:
            logger.warning("Qdrant collection init failed on startup", exc_info=True)
        _shared_qdrant_store = store
    return _shared_qdrant_store


async def close_qdrant_store() -> None:
    global _shared_qdrant_store
    if _shared_qdrant_store is not None:
        await _shared_qdrant_store.close()
        _shared_qdrant_store = None


def get_shared_qdrant_store() -> QdrantStore | None:
    return _shared_qdrant_store


def get_vector_store(session: AsyncSession, backend: str | None = None) -> VectorStore:
    choice = (backend or os.getenv("VECTOR_STORE") or VECTOR_STORE).lower()
    if choice == "qdrant":
        return _shared_qdrant_store if _shared_qdrant_store is not None else get_qdrant_store()
    if choice == "pgvector":
        return PgVectorStore(session)
    raise ValueError(f"Unsupported vector store: {choice}")
