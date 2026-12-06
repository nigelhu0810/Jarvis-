from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User, Conversation, Message

class ConversationNotFound(Exception):
    pass

class LocalUserNotFound(Exception):
    pass

async def create_conversation(
        db: AsyncSession,
        user_id: int,
        title:str
) -> Conversation:

    async with db.begin():
        user = await db.get(User, user_id)

        if user is None:
            raise LocalUserNotFound()

        conversation = Conversation(
            user_id=user_id,
            title=title
        )
        db.add(conversation)

        await db.flush()
        await db.refresh(conversation)

    return conversation

async def list_conversations(
        db: AsyncSession,
        user_id: int
) -> list[Conversation]:

    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.id.desc())
    )

    result = await db.execute(statement)

    return list(result.scalars().all())

async def require_conversation(
        db: AsyncSession,
        conversation_id: int,
        user_id: int
) -> Conversation:

    statement = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id
    )

    result = await db.execute(statement)
    conversation = result.scalar_one_or_none()

    if conversation is None:
        raise ConversationNotFound()

    return conversation

async def get_messages(
    db: AsyncSession,
    conversation_id: int
) -> list[Message]:

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.asc())
    )

    result = await db.execute(statement)

    return list(result.scalars().all())

async def get_recent_messages(
        db: AsyncSession,
        conversation_id: int,
        limit: int = 20
) -> list[Message]:

    statement = (
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.role.in_(["user", "assistant"])
        )
        .order_by(Message.id.desc())
        .limit(limit)
    )

    result = await db.execute(statement)

    messages = result.scalars().all()

    messages.reverse()

    return messages

async def save_exchange(
        db: AsyncSession,
        conversation_id: int,
        user_message: str,
        assistant_reply: str
) -> None:

    db.add(
        Message(
            conversation_id=conversation_id,
            role="user",
            content=user_message
        )
    )
    
    await db.flush()

    db.add(
        Message(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_reply
        )
    )

    await db.flush()