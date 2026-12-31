import os
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel

from app.auth import get_membership

router = APIRouter(tags=["transcribe"])

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
WHISPER_MODEL = "whisper-large-v3-turbo"
MAX_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_TYPES = {"audio/webm", "audio/wav", "audio/mpeg", "audio/mp4"}


class TranscriptionOut(BaseModel):
    text: str


@router.post("/orgs/{org_id}/transcribe", response_model=TranscriptionOut)
async def transcribe(
    file: UploadFile,
    _member: dict = Depends(get_membership),
):
    content_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(400, "Unsupported audio format")

    data = await file.read(MAX_BYTES + 1)
    if not data:
        raise HTTPException(400, "Audio file is empty")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Audio file is too large")

    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(503, "Voice transcription is not configured")

    filename = Path(file.filename or "recording.webm").name or "recording.webm"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                GROQ_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                data={"model": WHISPER_MODEL},
                files={"file": (filename, data, content_type)},
            )
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise HTTPException(502, "Transcription service is unavailable") from error

    payload = response.json()
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str):
        raise HTTPException(502, "Invalid response from transcription service")

    return {"text": text.strip()}
