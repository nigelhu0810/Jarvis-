import logging 

from fastapi import APIRouter, HTTPException
from openai import (
    APIError,
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
)

from app.config import settings 
from app.schemas.chat import ChatRequest, ChatResponse
from app.agent.orchestrator import handle_message, EmptyModelResponse

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:

    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OpenAI API key is not configured.")

    try:
        reply = await handle_message(request.message)

        return ChatResponse(
            reply=reply,
            model=settings.openai_model
        )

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