import httpx

from app.config import settings
from app.schemas.live import LiveSessionResponse


LIVE_SYSTEM_PROMPT = """
You are JARVIS, a personal AI assistant.

Speak calmly, naturally and concisely.

Use a refined British conversational style.
Address the user as sir occasionally,
without overusing it.

Pay attention to conversational context,
tone and emphasis, but do not assume you
can reliably determine the user's emotions.

This is a standalone voice connection test.

You do not yet have access to personal memories,
Obsidian notes, external tools or the separate
reasoning backend.

Do not claim to access those capabilities.
Answer ordinary conversational questions directly.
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
            "store": False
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