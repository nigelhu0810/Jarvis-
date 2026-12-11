import asyncio
import hashlib
from uuid import uuid4

from sqlalchemy import select

from app.config import settings

from app.database.connection import (
    AsyncSessionLocal,
    engine
)

from app.database.models import (
    Document,
    DocumentChunk
)

from app.memory.embeddings import (
    embed_text,
    embed_texts
)


async def main():

    texts = [
        "FastAPI is a Python framework for building web APIs.",
        "PostgreSQL stores persistent relational data.",
        "Federated learning trains models across distributed clients."
    ]

    question = (
        "Which technology stores information "
        "in a relational database?"
    )

    # Generate embeddings before opening a transaction.
    embeddings = await embed_texts(texts)

    query_embedding = await embed_text(question)

    try:

        async with AsyncSessionLocal() as db:

            document = Document(
                user_id=settings.local_user_id,
                path=f"__smoke_test__/{uuid4()}.md",
                title="Vector smoke test",
                content_hash=hashlib.sha256(
                    "\n".join(texts).encode("utf-8")
                ).hexdigest()
            )

            db.add(document)

            await db.flush()

            for index, (content, embedding) in enumerate(
                zip(texts, embeddings)
            ):

                chunk = DocumentChunk(
                    document_id=document.id,
                    chunk_index=index,
                    content=content,
                    embedding_model=(
                        settings.openai_embedding_model
                    ),
                    embedding=embedding
                )

                db.add(chunk)

            await db.flush()

            print("Successfully inserted vectors.")

            distance = (
                DocumentChunk.embedding.cosine_distance(
                    query_embedding
                )
            )

            statement = (
                select(
                    DocumentChunk.content,
                    distance.label("distance")
                )
                .where(
                    DocumentChunk.document_id == document.id,
                    DocumentChunk.embedding_model
                    == settings.openai_embedding_model
                )
                .order_by(distance)
                .limit(3)
            )

            result = await db.execute(statement)

            print(f"\nQuery: {question}\n")

            for content, distance_value in result.all():

                similarity = 1 - distance_value

                print(f"Similarity: {similarity:.4f}")
                print(f"Content: {content}")
                print("-" * 40)

            # Do not leave test records in the database.
            await db.rollback()

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())