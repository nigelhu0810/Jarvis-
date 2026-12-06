import logging 
import asyncio
import json
from contextlib import aclosing
from fastapi.responses import StreamingResponse
from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError


from openai import (
    APIError,
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
)
from app.config import settings 
from app.database.connection import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.agent.orchestrator import handle_message, EmptyModelResponse
from app.services.conversation import ConversationNotFound

from app.agent.orchestrator import load_chat_history, stream_message

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db)
) -> ChatResponse:
    
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OpenAI API key is not configured.")

    try:
        reply = await handle_message(
            db=db,
            user_id=settings.local_user_id,
            conversation_id=request.conversation_id,
            message=request.message
        )

        return ChatResponse(
            conversation_id=request.conversation_id,
            reply=reply,
            model=settings.openai_model
        )

    except ConversationNotFound:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )
    
    except SQLAlchemyError:
        logger.exception("Database operation failed")
        raise HTTPException(status_code=503, detail="Database operation failed.")

    except APITimeoutError:
        logger.warning("LLM request timed out")
        raise HTTPException(status_code=504, detail="LLM request timed out.")

    except RateLimitError:
        logger.warning("LLM request rate limited")
        raise HTTPException(status_code=503, detail="LLM request rate limited.")
    
    except APIConnectionError:
        logger.warning("LLM request connection error")
        raise HTTPException(status_code=503, detail="LLM request connection error.")
    
    except (APIError, EmptyModelResponse) as exc:
        logger.warning("LLM request failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="AI service failed to generate a response.")


def encode_event(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"

@router.post("/chat/stream", response_class=StreamingResponse)

async def chat_stream(request: ChatRequest):

    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OpenAI API key is not configured.")

    user_id = settings.local_user_id
    conversation_id = request.conversation_id

    # Validate ownership before starting the stream.
    try: 
        history = await load_chat_history(
            user_id=user_id,
            conversation_id=conversation_id
        )
    except ConversationNotFound:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database operation failed.")

    async def event_generator():

        try:
            async with aclosing(
                stream_message(
                    user_id=user_id,
                    conversation_id=conversation_id,
                    message=request.message,
                    history=history
                )
            ) as stream:

                async for delta in stream:

                    yield encode_event({
                        "type": "delta",
                        "text": delta
                    })

            yield encode_event({
                "type": "done",
                "conversation_id": conversation_id
            })

        except asyncio.CancelledError:
            logger.info("Chat stream cancelled")
            raise

        except Exception as exc:

            logger.exception("Streaming failed")
            
            yield encode_event({
                "type": "error",
                "detail": "Failed to complete the response."
            })

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )