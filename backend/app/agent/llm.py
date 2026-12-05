from openai import AsyncOpenAI

from app.config import settings
from app.agent.prompts import JARVIS_SYSTEM_PROMPT

async def generate_response(message: str) -> str:

    if not settings.openai_api_key:
        raise RuntimeError("OpenAI API key is not set.")

    async with AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout = 30.0,
        max_retries=1
    ) as client:
        
        response = await client.responses.create(
            model=settings.openai_model,
            instructions=JARVIS_SYSTEM_PROMPT,
            input=message,
            max_output_tokens=1000,
            store=False
        )
        return response.output_text