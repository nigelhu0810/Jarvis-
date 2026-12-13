import logging

import httpx

from fastapi import (
    APIRouter,
    HTTPException,
    Request
)

from app.config import settings

from app.schemas.live import (
    LiveSessionRequest,
    LiveSessionResponse
)

from app.voice.live import create_live_session


router = APIRouter()

logger = logging.getLogger(__name__)

ALLOWED_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173"
}


@router.post(
    "/voice/live/session",
    response_model=LiveSessionResponse,
    status_code=201
)
async def start_live_session(
    payload: LiveSessionRequest,
    request: Request
):

    if request.headers.get("origin") not in ALLOWED_ORIGINS:

        raise HTTPException(
            status_code=403,
            detail="Unexpected request origin."
        )

    if not settings.openai_api_key:

        raise HTTPException(
            status_code=503,
            detail="OpenAI API key is not configured."
        )

    if not payload.sdp.startswith("v=0"):

        raise HTTPException(
            status_code=400,
            detail="Invalid SDP offer."
        )

    try:

        return await create_live_session(
            payload.sdp
        )

    except httpx.TimeoutException:

        raise HTTPException(
            status_code=504,
            detail="Live session creation timed out."
        )

    except httpx.HTTPStatusError as exc:

        logger.error(
            "Live API returned HTTP %s",
            exc.response.status_code
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Live API rejected the session: "
                f"HTTP {exc.response.status_code}."
            )
        )

    except httpx.RequestError:

        raise HTTPException(
            status_code=502,
            detail="Could not connect to the Live API."
        )