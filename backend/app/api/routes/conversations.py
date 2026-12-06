from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database.connection import get_db

from app.schemas.conversation import (
    ConversationCreate,
    ConversationSummary,
    ConversationDetail,
    MessageResponse
)

from app.services.conversation import (
    create_conversation,
    list_conversations,
    require_conversation,
    get_messages,
    ConversationNotFound,
    LocalUserNotFound
)


router = APIRouter()


@router.post(
    "/conversations",
    response_model=ConversationSummary,
    status_code=201
)
async def create(
    request: ConversationCreate,
    db: AsyncSession = Depends(get_db)
):

    try:
        return await create_conversation(
            db,
            settings.local_user_id,
            request.title
        )

    except LocalUserNotFound:
        raise HTTPException(
            status_code=503,
            detail="Local JARVIS user is not configured."
        )


@router.get(
    "/conversations",
    response_model=list[ConversationSummary]
)
async def get_all(
    db: AsyncSession = Depends(get_db)
):

    return await list_conversations(
        db,
        settings.local_user_id
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetail
)
async def get_one(
    conversation_id: int,
    db: AsyncSession = Depends(get_db)
):

    try:
        conversation = await require_conversation(
            db,
            conversation_id,
            settings.local_user_id
        )

        messages = await get_messages(
            db,
            conversation_id
        )

        return ConversationDetail(
            id=conversation.id,
            title=conversation.title,
            created_at=conversation.created_at,
            messages=[
                MessageResponse.model_validate(message)
                for message in messages
            ]
        )

    except ConversationNotFound:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )