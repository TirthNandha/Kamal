"""Capture routes: add commitments by text, document, or voice transcript.

The Capture bar in the cockpit posts here. Each path funnels into the Watcher
agent, which extracts commitments via Gemini.
"""

from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

from app.agents import watcher
from app.logging_config import get_logger
from app.models import CommitmentSource
from app.runtime import resolve_user
from app.tools.document_tools import extract_from_document
from app.tools.voice_tools import transcribe_voice
from app.views import commitment_view

log = get_logger("routes.capture")
router = APIRouter(prefix="/capture", tags=["capture"])


class TextCapture(BaseModel):
    text: str


@router.post("/text")
def capture_text(request: Request, body: TextCapture) -> dict:
    user = resolve_user(request)
    commitments = watcher.from_text(user, body.text, source=CommitmentSource.MANUAL)
    return {"commitments": [commitment_view(c) for c in commitments]}


@router.post("/voice")
def capture_voice(request: Request, body: TextCapture) -> dict:
    """Voice capture. The client transcribes speech to text and posts it here.

    (Server-side Google Speech-to-Text is wired as an alternate path in
    tools/voice_tools.py for audio uploads.)
    """
    user = resolve_user(request)
    commitments = watcher.from_text(user, body.text, source=CommitmentSource.VOICE)
    return {"commitments": [commitment_view(c) for c in commitments]}


@router.post("/voice-audio")
async def capture_voice_audio(
    request: Request, file: UploadFile = File(...), encoding: str = Form("WEBM_OPUS")
) -> dict:
    """Transcribe an uploaded audio clip via Google Speech-to-Text, then extract."""
    user = resolve_user(request)
    audio = await file.read()
    result = transcribe_voice(audio, encoding=encoding)
    if not result.get("ok") or not result.get("transcript"):
        raise HTTPException(status_code=502, detail=result.get("error", "transcription failed"))
    commitments = watcher.from_text(user, result["transcript"], source=CommitmentSource.VOICE)
    return {"transcript": result["transcript"], "commitments": [commitment_view(c) for c in commitments]}


@router.post("/document")
async def capture_document(request: Request, file: UploadFile = File(...), note: str = Form("")) -> dict:
    user = resolve_user(request)
    data = await file.read()
    text = extract_from_document(filename=file.filename or "upload", data=data)
    if note:
        text = f"{note}\n\n{text}"
    commitments = watcher.from_text(user, text, source=CommitmentSource.DOCUMENT)
    return {"commitments": [commitment_view(c) for c in commitments]}
