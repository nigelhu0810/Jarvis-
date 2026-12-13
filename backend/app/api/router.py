from fastapi import APIRouter
from app.api.routes import health, chat, conversations, voice, memories, live

api_router = APIRouter()

api_router.include_router(
    health.router,
    tags=["Health"]
)

api_router.include_router(
    chat.router,
    tags=["Chat"]
)

api_router.include_router(
    conversations.router,
    tags=["Conversations"]
)

api_router.include_router(
    voice.router,
    tags=["Voice"]
)

api_router.include_router(
    memories.router,
    tags=["Memory"]
)

api_router.include_router(
    live.router,
    tags=["Live Voice"]
)
