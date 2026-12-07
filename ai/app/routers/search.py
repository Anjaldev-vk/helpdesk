from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_membership
from app.db import get_session
from app.embeddings import embed_query
from app.models import Chunk, Document

router = APIRouter(tags=["search"])


async def retrieve(session: AsyncSession, org_id: int, question: str, limit: int = 3):
    vector = await run_in_threadpool(embed_query, question)
    distance = Chunk.embedding.cosine_distance(vector)
    rows = await session.execute(
        select(Chunk.text, Document.filename, distance.label("distance"))
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.org_id == org_id)
        .order_by(distance)
        .limit(limit)
    )
    return rows.all()


@router.get("/orgs/{org_id}/search")
async def search(
    q: str = Query(min_length=2, max_length=500),
    member: dict = Depends(get_membership),
    session: AsyncSession = Depends(get_session),
):
    rows = await retrieve(session, member["org_id"], q)
    return [
        {"filename": r.filename, "text": r.text, "score": round(1 - r.distance, 3)}
        for r in rows
    ]
