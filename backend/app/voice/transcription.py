from openai import AsyncOpenAI

from app.config import settings

async def transcribe_audio(
        audio: bytes,
        filename: str,
        content_type: str
) -> str:
    
    if not settings.openai_api_key:
        raise RuntimeError(
            "OpenAI API key is not configured"
        )
    
    async with AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout=60.0,
        max_retries=1
    ) as client:

        transcription = await client.audio.transcriptions.create(
            model=settings.openai_transcript_model,
            file=(
                filename,
                audio,
                content_type
            )
        )

        return transcription.text