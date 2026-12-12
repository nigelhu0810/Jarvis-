from fastapi import APIRouter, HTTPException

from openai import APIError

from sqlalchemy import (
    select,
    update,
    delete,
    func
)

from app.config import settings

from app.database.connection import AsyncSessionLocal
from app.database.models import Memory
from app.memory.embeddings import embed_text

from app.schemas.memory import (
    MemoryResponse,
    MemoryUpdate,
    MemoryDeleteResponse
)

router = APIRouter()

MEMORY_COLUMNS = (
    Memory.id,
    Memory.key,
    Memory.category,
    Memory.content,
    Memory.created_at,
    Memory.updated_at
)


@router.get(
    "/memories", response_model=list[MemoryResponse]
)
async def list_memories():
    async with AsyncSessionLocal() as db:

        statement = (
            select(*MEMORY_COLUMNS)
            .where(Memory.user_id == settings.local_user_id)
            .order_by(Memory.created_at.desc(), Memory.id)
        )
        result = await db.execute(statement)

        return [MemoryResponse.model_validate(dict(row)) for row in result.mappings().all()]

@router.patch(
    "/memories/{memory_id}",
    response_model=MemoryResponse
)
async def update_memory(
    memory_id: int,
    payload: MemoryUpdate
):

    user_id = settings.local_user_id

    # Verify ownership and check the memory version.

    async with AsyncSessionLocal() as db:

        result = await db.execute(
            select(
                Memory.id,
                Memory.updated_at
            )
            .where(
                Memory.id == memory_id,
                Memory.user_id == user_id
            )
        )

        existing = result.one_or_none()

        if existing is None:

            raise HTTPException(
                status_code=404,
                detail="Memory not found."
            )

        if (
            existing.updated_at
            != payload.expected_updated_at
        ):

            raise HTTPException(
                status_code=409,
                detail="Memory has changed. Refresh and try again."
            )

    # Generate the replacement embedding outside
    # the database transaction.

    try:

        embedding = await embed_text(
            payload.content
        )

    except APIError:

        raise HTTPException(
            status_code=502,
            detail="Could not generate the memory embedding."
        )

    # Atomically update the text and embedding.

    async with AsyncSessionLocal() as db:

        async with db.begin():

            statement = (
                update(Memory)
                .where(
                    Memory.id == memory_id,
                    Memory.user_id == user_id,
                    Memory.updated_at
                    == payload.expected_updated_at
                )
                .values(
                    content=payload.content,
                    embedding=embedding,
                    embedding_model=(
                        settings.openai_embedding_model
                    ),
                    updated_at=func.now()
                )
                .returning(*MEMORY_COLUMNS)
            )

            result = await db.execute(statement)

            row = result.mappings().one_or_none()

            if row is None:

                raise HTTPException(
                    status_code=409,
                    detail="Memory changed during the update."
                )

            response = MemoryResponse.model_validate(
                dict(row)
            )

    return response


@router.delete(
    "/memories/{memory_id}",
    response_model=MemoryDeleteResponse
)
async def delete_memory(
    memory_id: int
):

    async with AsyncSessionLocal() as db:

        async with db.begin():

            statement = (
                delete(Memory)
                .where(
                    Memory.id == memory_id,
                    Memory.user_id == settings.local_user_id
                )
                .returning(Memory.id)
            )

            result = await db.execute(statement)

            deleted_id = result.scalar_one_or_none()

            if deleted_id is None:

                raise HTTPException(
                    status_code=404,
                    detail="Memory not found."
                )

    return MemoryDeleteResponse(
        deleted=True
    )