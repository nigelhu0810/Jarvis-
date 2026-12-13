import logging
import asyncio
import httpx
from openai import APIError
from sqlalchemy.exc import SQLAlchemyError

from fastapi import (
    APIRouter,
    HTTPException,
    Request
)

from app.config import settings
from app.services.conversation import ConversationNotFound
from app.voice.delegation import handle_live_delegation

from app.schemas.live import (
    LiveSessionRequest,
    LiveSessionResponse,
    LiveDelegationRequest,
    LiveDelegationResponse,
    LiveArchiveRequest,
    LiveArchiveResponse
)

from app.voice.live import create_live_session
from app.voice.archive import archive_live_session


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

@router.post(
    "/voice/live/delegate",
    response_model=LiveDelegationResponse
)
async def delegate_live_request(
    payload: LiveDelegationRequest,
    request: Request
):

    if request.headers.get("origin") not in ALLOWED_ORIGINS:

        raise HTTPException(
            status_code=403,
            detail="Unexpected request origin."
        )

    try:

        reply = await asyncio.wait_for(
            handle_live_delegation(
                user_id=settings.local_user_id,
                payload=payload
            ),
            timeout=45.0
        )

    except ConversationNotFound:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    except TimeoutError:

        raise HTTPException(
            status_code=504,
            detail="Backend reasoning timed out."
        )

    except (APIError, SQLAlchemyError, RuntimeError):

        logger.exception(
            "Live delegation failed."
        )

        raise HTTPException(
            status_code=502,
            detail="Backend reasoning failed."
        )

    return LiveDelegationResponse(
        delegation_id=payload.delegation_id,
        reply=reply
    )

@router.post(
    "/voice/live/archive",
    response_model=LiveArchiveResponse
)
async def save_live_archive(
    payload: LiveArchiveRequest,
    request: Request
):

    if request.headers.get("origin") not in ALLOWED_ORIGINS:

        raise HTTPException(
            status_code=403,
            detail="Unexpected request origin."
        )

    return await archive_live_session(
        user_id=settings.local_user_id,
        payload=payload
    )