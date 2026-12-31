import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_membership
from app.db import get_session
from app.embeddings import chunk_text, embed_passages
from app.models import Chunk, Document
from app.vector_store import (
    ChunkRecord,
    get_qdrant_store,
    get_shared_qdrant_store,
    qdrant_enabled,
)

router = APIRouter(prefix="/orgs/{org_id}/documents", tags=["documents"])
logger = logging.getLogger(__name__)
MAX_BYTES = 1_000_000


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    created_at: datetime


@router.post("", response_model=DocumentOut, status_code=201)
async def upload(
    file: UploadFile,
    member: dict = Depends(get_membership),
    session: AsyncSession = Depends(get_session),
):
    if member["role"] == "member":
        raise HTTPException(403, "Only agents and owners can upload")
    name = file.filename or ""
    if not name.lower().endswith((".txt", ".md")):
        raise HTTPException(400, "Only .txt and .md files for now")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is too large")
    try:
        content = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise HTTPException(400, "File must be UTF-8 text") from error

    pieces = chunk_text(content)
    if not pieces:
        raise HTTPException(400, "File is empty")
    # Embedding is CPU work, so keep it off the event loop
    vectors = await run_in_threadpool(embed_passages, pieces)

    document = Document(
        org_id=member["org_id"],
        filename=name[:255],
        content=content,
        uploaded_by=member["user_id"],
    )
    session.add(document)
    await session.flush()  # gives us document.id
    chunks = [
        Chunk(document_id=document.id, org_id=member["org_id"], text=t, embedding=v)
        for t, v in zip(pieces, vectors, strict=True)
    ]
    session.add_all(chunks)
    await session.flush()  # assigns chunk.id for Qdrant point IDs
    await session.commit()
    await session.refresh(document)

    if qdrant_enabled():
        records = [
            ChunkRecord(
                id=chunk.id,
                org_id=chunk.org_id,
                document_id=document.id,
                filename=document.filename,
                text=chunk.text,
                embedding=vector,
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        shared = get_shared_qdrant_store()
        qdrant = shared if shared is not None else get_qdrant_store()
        try:
            await qdrant.upsert_chunks(records)
        except Exception:
            logger.warning(
                "Qdrant sync failed on upload for org_id=%s document_id=%s",
                member["org_id"],
                document.id,
                exc_info=True,
            )
        finally:
            if shared is None:
                await qdrant.close()

    return document


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    member: dict = Depends(get_membership),
    session: AsyncSession = Depends(get_session),
):
    result = await session.scalars(
        select(Document)
        .where(Document.org_id == member["org_id"])
        .order_by(Document.id.desc())
    )
    return result.all()


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: int,
    member: dict = Depends(get_membership),
    session: AsyncSession = Depends(get_session),
):
    if member["role"] == "member":
        raise HTTPException(403, "Only agents and owners can delete documents")
    document = await session.scalar(
        select(Document).where(
            Document.id == document_id, Document.org_id == member["org_id"]
        )
    )
    if document is None:
        raise HTTPException(404, "Document not found")
    await session.delete(document)  # the database cascades to the chunks
    await session.commit()

    if qdrant_enabled():
        shared = get_shared_qdrant_store()
        qdrant = shared if shared is not None else get_qdrant_store()
        try:
            await qdrant.delete_document(org_id=member["org_id"], document_id=document_id)
        except Exception:
            logger.warning(
                "Qdrant delete failed for org_id=%s document_id=%s",
                member["org_id"],
                document_id,
                exc_info=True,
            )
        finally:
            if shared is None:
                await qdrant.close()
