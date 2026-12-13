import httpx

from app.config import settings
from app.schemas.live import LiveSessionResponse


LIVE_SYSTEM_PROMPT = """
You are JARVIS, a personal intelligent assistant.

Speak naturally, calmly and concisely, with a refined
British conversational style.

Address the user as sir occasionally, without overusing it.

Pay attention to tone, emphasis, pauses and conversational
context. You may recognize humor or sarcasm, but do not
assume that you can reliably determine the user's emotions.

Handle greetings, acknowledgments and simple social
conversation directly.

Delegate to the backend when the user asks about:

- Personal information, preferences or previous conversations
- Research, projects, coursework or career plans
- Information stored in personal memory or Obsidian
- Complex reasoning, mathematics, programming or analysis

The backend has access to the user's personal knowledge
and the primary reasoning model.

Do not invent personal information while waiting for the backend.

Continue the conversation naturally while backend work
is being performed.

When backend results arrive, communicate them accurately
and naturally. Do not invent additional results.

If the user's request is unclear, ask for clarification.

You do not yet have tools that can perform external actions,
such as sending emails or modifying files.
"""


async def create_live_session(
    sdp: str
) -> LiveSessionResponse:

    payload = {
        "session": {
            "model": settings.openai_live_model,
            "instructions": LIVE_SYSTEM_PROMPT,
            "audio": {
                "output": {
                    "voice": settings.openai_live_voice
                }
            },
            "store": False,
            "delegation": {"type": "client"}
        },
        "transport": {
            "type": "webrtc",
            "sdp": sdp
        }
    }

    headers = {
        "Authorization": (
            f"Bearer {settings.openai_api_key}"
        )
    }

    async with httpx.AsyncClient(
        timeout=30.0
    ) as client:

        response = await client.post(
            "https://api.openai.com/v1/live/sessions",
            headers=headers,
            json=payload
        )

        response.raise_for_status()

        result = response.json()

    return LiveSessionResponse(
        session_id=result["session"]["id"],
        sdp=result["transport"]["sdp"]
    )