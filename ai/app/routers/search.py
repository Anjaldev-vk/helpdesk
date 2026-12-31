import os

from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_membership
from app.config import VECTOR_STORE
from app.db import get_session
from app.embeddings import embed_query
from app.models import Chunk
from app.vector_store import (
    QdrantStore,
    SearchHit,
    get_shared_qdrant_store,
    get_vector_store,
)

router = APIRouter(tags=["search"])


async def _filter_existing_chunks(
    session: AsyncSession, org_id: int, hits: list[SearchHit]
) -> list[SearchHit]:
    chunk_ids = [h.chunk_id for h in hits if h.chunk_id is not None]
    if not chunk_ids:
        return hits
    existing = set(
        await session.scalars(
            select(Chunk.id).where(Chunk.id.in_(chunk_ids), Chunk.org_id == org_id)
        )
    )
    return [h for h in hits if h.chunk_id is None or h.chunk_id in existing]


async def retrieve(
    session: AsyncSession,
    org_id: int,
    question: str,
    limit: int = 3,
    backend: str | None = None,
) -> list[SearchHit]:
    vector = await run_in_threadpool(embed_query, question)
    choice = (backend or os.getenv("VECTOR_STORE") or VECTOR_STORE).lower()
    shared = get_shared_qdrant_store() if choice == "qdrant" else None
    store = get_vector_store(session, backend=choice)
    owns_store = shared is None or store is not shared
    try:
        fetch_limit = limit * 2 if isinstance(store, QdrantStore) else limit
        hits = await store.search(org_id=org_id, vector=vector, limit=fetch_limit)
    finally:
        if owns_store:
            await store.close()

    if isinstance(store, QdrantStore) and hits and session is not None:
        hits = await _filter_existing_chunks(session, org_id, hits)
    return hits[:limit]


@router.get("/orgs/{org_id}/search")
async def search(
    q: str = Query(min_length=2, max_length=500),
    member: dict = Depends(get_membership),
    session: AsyncSession = Depends(get_session),
):
    rows = await retrieve(session, member["org_id"], q)
    return [{"filename": r.filename, "text": r.text, "score": r.score} for r in rows]
