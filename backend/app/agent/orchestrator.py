import logging
import json

from app.agent.llm import generate_response, ChatTurn
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.conversation import (
    require_conversation,
    get_recent_messages,
    save_exchange
)
from collections.abc import AsyncGenerator
from contextlib import aclosing

from app.agent.llm import stream_response
from app.database.connection import AsyncSessionLocal
from app.memory.retrieval import build_knowledge_context
from app.config import settings
from app.memory.learned import learn_from_message

from openai import APIError
from sqlalchemy.exc import SQLAlchemyError


class EmptyModelResponse(Exception):
    pass

async def handle_message(
        db: AsyncSession,
        user_id: int,
        conversation_id: int,
        message: str
) -> str:

    # 1. Verify ownership and retrieve history
    async with db.begin():

        await require_conversation(
            db,
            conversation_id,
            user_id
        )

        previous_messages = await get_recent_messages(
            db,
            conversation_id
        )

        history: list[ChatTurn] = []

        for previous in previous_messages:
            if previous.role == "user":
                history.append({
                    "role": "user",
                    "content": previous.content
                })
            elif previous.role == "assistant":
                history.append({
                    "role": "assistant",
                    "content": previous.content
                })

    knowledge_context = await build_knowledge_context(user_id, query=message)

    #2 Generate the response
    reply = await generate_response(
        message=message,
        history=history,
        knowledge_context=knowledge_context
    )

    if not reply or not reply.strip():
        raise EmptyModelResponse(
            "The model returned an empty response"
        )
    
    #3. Store the completed exchange
    async with db.begin():

        await require_conversation(
            db=db,
            conversation_id=conversation_id,
            user_id=user_id
        )

        await save_exchange(
            db=db,
            conversation_id=conversation_id,
            user_message=message,
            assistant_reply=reply
)
        await update_personal_memory(
            user_id=user_id,
            message=message
        )

    return reply
    
async def load_chat_history(
        user_id: int,
        conversation_id: int
) -> list[ChatTurn]:

    history: list[ChatTurn] = []

    async with AsyncSessionLocal() as db:
        async with db.begin():

            await require_conversation(
                db,
                conversation_id,
                user_id
            )

            previous_messages = await get_recent_messages(
                db,
                conversation_id
            )

            for previous in previous_messages:
                if previous.role == "user":
                    history.append({
                        "role": "user",
                        "content": previous.content
                    })
                elif previous.role == "assistant":
                    history.append({
                        "role": "assistant",
                        "content": previous.content
                    })

    return history

async def stream_message(
        user_id: int, 
        conversation_id: int,
        message: str,
        history: list[ChatTurn]
) -> AsyncGenerator[str, None]:

    reply_parts: list[str] = []

    knowledge_context = await get_knowledge_context(
    user_id=user_id,
    message=message
    )
    # 1. Generate and forward each text delta
    async with aclosing(
        stream_response(
            message=message,
            history=history,
            knowledge_context=knowledge_context
        )
    ) as stream:

        async for delta in stream:
            reply_parts.append(delta)
            yield delta

    # 2. Reconstruct the complete response.
    reply = "".join(reply_parts)

    if not reply.strip():
        raise EmptyModelResponse(
            "The model returned an empty response"
        )
    
    # 3. Store the completed exchange
    async with AsyncSessionLocal() as db:
        async with db.begin():

            await require_conversation(
                db=db,
                conversation_id=conversation_id,
                user_id=user_id
            )

            await save_exchange(
                db=db,
                conversation_id=conversation_id,
                user_message=message,
                assistant_reply=reply
            )

            await update_personal_memory(
                user_id=user_id,
                message=message
            )
logger = logging.getLogger(__name__)

async def get_knowledge_context(
    user_id: int,
    message: str
) -> str:
    try:

        return await build_knowledge_context(user_id, query=message)

    except (APIError, SQLAlchemyError) as exc:

        logger.warning("Knowledge context retrieval failed: %s", type(exc).__name__)

        return json.dumps({
            "status": "unavailable",
            "notes": []
        })

async def update_personal_memory(
    user_id: int,
    message: str
) -> None:

    if not settings.personal_memory_enabled:
        return

    try:

        saved = await learn_from_message(
            user_id=user_id,
            message=message
        )

        logger.info(
            "Personal memories saved or updated: %d",
            saved
        )

    except Exception as exc:

        logger.warning(
            "Personal memory update failed: %s",
            type(exc).__name__
        )