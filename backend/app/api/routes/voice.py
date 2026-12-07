import logging
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    File,
    UploadFile,
    HTTPException
)

from openai import APIError

from app.config import settings
from app.schemas.voice import TranscriptionResponse
from app.voice.transcription import transcribe_audio


router = APIRouter()
logger = logging.getLogger(__name__)

MAX_AUDIO_SIZE = 20 * 1024 * 1024

SUPPORTED_EXTENSIONS = {
    ".webm",
    ".mp4",
    ".m4a",
    ".wav",
    ".mp3",
    ".ogg"
}


@router.post(
    "/voice/transcribe",
    response_model=TranscriptionResponse
)
async def transcribe(
    file: Annotated[UploadFile, File()]
) -> TranscriptionResponse:

    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="Speech recognition is not configured."
        )

    filename = file.filename or "recording.webm"
    extension = Path(filename).suffix.lower()

    try:
        if extension not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=415,
                detail="Unsupported audio format."
            )

        audio = await file.read(MAX_AUDIO_SIZE + 1)

        if not audio:
            raise HTTPException(
                status_code=400,
                detail="Audio recording is empty."
            )

        if len(audio) > MAX_AUDIO_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Audio recording is too large."
            )

        transcript = await transcribe_audio(
            audio=audio,
            filename=filename,
            content_type=(
                file.content_type
                or "application/octet-stream"
            )
        )

        if not transcript.strip():
            raise HTTPException(
                status_code=422,
                detail="No speech was recognized."
            )

        return TranscriptionResponse(
            transcript=transcript.strip()
        )

    except APIError:
        logger.exception("Transcription failed")

        raise HTTPException(
            status_code=502,
            detail="Speech recognition failed."
        )

    finally:
        await file.close()