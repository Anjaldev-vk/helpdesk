from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_membership
from db import get_session
from models import Document

router = APIRouter(prefix="/orgs/{org_id}/documents", tags=["documents"])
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
    except UnicodeDecodeError:
        raise HTTPException(400, "File must be UTF-8 text")

    document = Document(
        org_id=member["org_id"], filename=name[:255],
        content=content, uploaded_by=member["user_id"],
    )
    session.add(document)
    await session.commit()
    await session.refresh(document)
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
