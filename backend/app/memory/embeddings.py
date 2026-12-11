from openai import AsyncOpenAI

from app.config import settings


EMBEDDING_DIMENSIONS = 1536


async def embed_texts(
    texts: list[str]
) -> list[list[float]]:

    if not texts:
        return []

    if any(not text.strip() for text in texts):
        raise ValueError(
            "Embedding input cannot be empty."
        )

    if not settings.openai_api_key:
        raise RuntimeError(
            "OpenAI API key is not configured."
        )

    async with AsyncOpenAI(
        api_key=settings.openai_api_key,
        timeout=30.0,
        max_retries=1
    ) as client:

        response = await client.embeddings.create(
            model=settings.openai_embedding_model,
            input=texts,
            dimensions=EMBEDDING_DIMENSIONS,
            encoding_format="float"
        )

        ordered = sorted(
            response.data,
            key=lambda item: item.index
        )

        embeddings = [
            item.embedding
            for item in ordered
        ]

        if len(embeddings) != len(texts):
            raise RuntimeError(
                "Unexpected number of embeddings."
            )

        for embedding in embeddings:
            if len(embedding) != EMBEDDING_DIMENSIONS:
                raise RuntimeError(
                    "Unexpected embedding dimensions."
                )

        return embeddings


async def embed_text(
    text: str
) -> list[float]:

    embeddings = await embed_texts([text])

    return embeddings[0]