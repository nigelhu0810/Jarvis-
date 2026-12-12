import re

from sqlalchemy import select

from app.config import settings
from app.database.connection import AsyncSessionLocal
from app.database.models import Memory

from app.memory.embeddings import embed_text
from app.memory.extraction import (
    extract_memories,
    MemoryCandidate
)

async def load_memory_catalog(
    user_id: int
)-> list[dict]:

    async with AsyncSessionLocal() as db:

        statement = (
            select(
                Memory.key,
                Memory.category,
                Memory.content
            )
            .where(Memory.user_id == user_id)
            .order_by(Memory.updated_at.desc())
            .limit(100)
        )

        result = await db.execute(statement)

        return [
            {
                "key": row.key,
                "category": row.category,
                "content": row.content
            }
            for row in result.all()
        ]

def valid_candidate(
    candidate: MemoryCandidate,
    message: str
) -> bool:

    if not re.fullmatch(
        r"[a-z][a-z0-9_]{0,99}",
        candidate.key
    ):
        return False

    if not candidate.content.strip():
        return False

    if len(candidate.content) > 500:
        return False

    if not candidate.evidence.strip():
        return False

    if candidate.evidence not in message:
        return False
    
    return True

async def save_memory_candidate(
    user_id: int,
    candidate: MemoryCandidate
) -> bool:

    content = candidate.content.strip()

    # First check whether an update is necessary.
    async with AsyncSessionLocal() as db:

        result = await db.execute(
            select(
                Memory.content,
                Memory.embedding_model
            )
            .where(
                Memory.user_id == user_id,
                Memory.key == candidate.key
            )
        )

        existing = result.one_or_none()

        if existing is not None:

            if existing.content.casefold() == content.casefold():

                if (
                    existing.embedding_model
                    == settings.openai_embedding_model
                ):
                    return False

            elif candidate.action != "update":
                return False

        elif candidate.action == "update":
            return False

    # Generate the embedding outside a transaction.
    embedding = await embed_text(content)

    async with AsyncSessionLocal() as db:

        async with db.begin():

            result = await db.execute(
                select(Memory)
                .where(
                    Memory.user_id == user_id,
                    Memory.key == candidate.key
                )
                .with_for_update()
            )

            memory = result.scalar_one_or_none()

            if memory is None:

                if candidate.action == "update":
                    return False

                memory = Memory(
                    user_id=user_id,
                    key=candidate.key,
                    category=candidate.category,
                    content=content,
                    embedding_model=(
                        settings.openai_embedding_model
                    ),
                    embedding=embedding
                )

                db.add(memory)

            else:

                if (
                    memory.content.casefold()
                    != content.casefold()
                    and candidate.action != "update"
                ):
                    return False

                memory.category = candidate.category
                memory.content = content
                memory.embedding = embedding
                memory.embedding_model = (
                    settings.openai_embedding_model
                )

    return True

async def learn_from_message(
    user_id: int,
    message: str
) -> int:

    existing = await load_memory_catalog(user_id)

    candidates = await extract_memories(
        message=message,
        existing_memories=existing
    )

    saved = 0

    seen_keys: set[str] = set()

    existing_contents = {
        memory["content"].strip().casefold()
        for memory in existing
    }

    for candidate in candidates:

        if not valid_candidate(candidate, message):
            continue

        if candidate.key in seen_keys:
            continue

        seen_keys.add(candidate.key)

        normalized = candidate.content.strip().casefold()

        if (
            candidate.action == "add"
            and normalized in existing_contents
        ):
            continue

        success = await save_memory_candidate(
            user_id=user_id,
            candidate=candidate
        )

        if success:

            existing_contents.add(normalized)

            saved += 1

    return saved


async def retrieve_personal_memories(
    user_id: int,
    query_embedding: list[float]
) -> list[dict]:

    async with AsyncSessionLocal() as db:

        distance = Memory.embedding.cosine_distance(
            query_embedding
        )

        semantic_statement = (
            select(
                Memory.id,
                Memory.key,
                Memory.category,
                Memory.content
            )
            .where(
                Memory.user_id == user_id,
                Memory.embedding_model
                == settings.openai_embedding_model,
                distance <= 0.70
            )
            .order_by(distance.asc(), Memory.id)
            .limit(5)
        )

        semantic_result = await db.execute(
            semantic_statement
        )

        preference_statement = (
            select(
                Memory.id,
                Memory.key,
                Memory.category,
                Memory.content
            )
            .where(
                Memory.user_id == user_id,
                Memory.category == "preference"
            )
            .order_by(Memory.updated_at.desc(), Memory.id)
            .limit(5)
        )

        preference_result = await db.execute(
            preference_statement
        )

        combined = {}

        for row in (
            preference_result.all()
            + semantic_result.all()
        ):

            combined[row.id] = {
                "key": row.key,
                "category": row.category,
                "content": row.content
            }

        return list(combined.values())