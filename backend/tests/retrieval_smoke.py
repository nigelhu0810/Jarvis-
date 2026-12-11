import asyncio
import sys

from app.config import settings
from app.database.connection import engine
from app.memory.retrieval import retrieve_knowledge


async def main():

    query = (
        " ".join(sys.argv[1:])
        or "What technologies am I using for JARVIS?"
    )

    try:

        results = await retrieve_knowledge(
            user_id=settings.local_user_id,
            query=query
        )

        print(f"\nQuery: {query}")
        print(f"Retrieved {len(results)} chunks.\n")

        for rank, chunk in enumerate(
            results,
            start=1
        ):

            print(f"Rank: {rank}")
            print(f"Source: {chunk.path}")
            print(f"Chunk: {chunk.chunk_index}")
            print(f"RRF score: {chunk.score:.5f}")
            print(f"Content: {chunk.content[:500]}")
            print("-" * 50)

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())