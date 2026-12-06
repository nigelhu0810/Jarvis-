from app.agent.llm import generate_response, ChatTurn
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.conversation import (
    require_conversation,
    get_recent_messages,
    save_exchange
)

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

    #2 Generate the response
    reply = await generate_response(
        message=message,
        history=history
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
    return reply
    
    