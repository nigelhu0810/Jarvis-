import asyncio

from app.database.connection import (
    AsyncSessionLocal,
    engine,
)

from app.database.models import (
    User,
    Conversation,
    Message,
)

async def main():
    try:
        async with AsyncSessionLocal() as session:

            user = User(name="Nigel")
            session.add(user)
            await session.flush()

            conversation = Conversation(user_id=user.id, title = "First JARVIS Conversation")
            session.add(conversation)
            await session.flush()

            message = Message(
                conversation_id=conversation.id,
                role="user",
                content="Hello, JARVIS!"
            )
            session.add(message)

            await session.flush()

            result = await session.get(Message, message.id)

            print(f"User ID: {user.id}")
            print(f"Conversation ID: {conversation.id}")
            print(f"Message ID: {message.id}")
            print(f"Retrieved Message ID: {result.content}")

            await session.rollback()

    finally:
        await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())