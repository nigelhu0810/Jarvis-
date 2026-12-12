import asyncio
import hashlib

from datetime import datetime, timezone

from sqlalchemy import select, delete, func

from app.config import settings

from app.database.connection import AsyncSessionLocal

from app.database.models import (
    Document,
    DocumentChunk
)

from app.memory.vault import (
    VaultDocument,
    get_vault_path,
    load_documents
)

from app.memory.chunking import chunk_text
from app.memory.embeddings import embed_texts


EMBEDDING_BATCH_SIZE = 32

def calculate_hash(content: str) -> str:

    return hashlib.sha256(content.encode("utf-8")).hexdigest()

async def get_index_state(
    user_id: int
) -> dict[str, tuple[str, int, int]]:

    async with AsyncSessionLocal() as db:

        statement = (
            select(
                Document.path,
                Document.content_hash,
                func.count(DocumentChunk.id),
                func.count(DocumentChunk.id).filter(
                    DocumentChunk.embedding_model
                    != settings.openai_embedding_model
                )
            )
            .outerjoin(
                DocumentChunk,
                DocumentChunk.document_id == Document.id
            )
            .where(
                Document.user_id == user_id
            )
            .group_by(
                Document.id,
                Document.path,
                Document.content_hash
            )
        )

        result = await db.execute(statement)

        return {
            path: (content_hash, chunk_count, outdated_count)
            for path, content_hash, chunk_count, outdated_count
            in result.all()
        }

async def embed_chunks(
    chunks: list[str]
) -> list[list[float]]:

    embeddings: list[list[float]] = []

    for start in range(
        0,
        len(chunks),
        EMBEDDING_BATCH_SIZE
    ):
        batch = chunks[start:start + EMBEDDING_BATCH_SIZE]
        batch_embeddings = await embed_texts(batch)
        embeddings.extend(batch_embeddings)

    return embeddings

async def replace_document(
    user_id: int,
    source: VaultDocument,
    content_hash: str,
    chunks: list[str],
    embeddings: list[list[float]]
) -> None:

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Chunks and embeddings must have equal lengths."
        )

    async with AsyncSessionLocal() as db:

        async with db.begin():

            statement = (
                select(Document)
                .where(
                    Document.user_id == user_id,
                    Document.path == source.path
                )
            )

            result = await db.execute(statement)

            document = result.scalar_one_or_none()

            if document is None:

                document = Document(
                    user_id=user_id,
                    path=source.path,
                    title=source.title,
                    content_hash=content_hash
                )

                db.add(document)

                await db.flush()

            else:

                document.title = source.title
                document.content_hash = content_hash
                document.updated_at = datetime.now(timezone.utc)

                await db.execute(
                    delete(DocumentChunk)
                    .where(
                        DocumentChunk.document_id
                        == document.id
                    )
                )

            for index, (content, embedding) in enumerate(
                zip(chunks, embeddings, strict=True)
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

async def prune_missing_documents(
    user_id: int,
    missing_paths: set[str]
) -> int:

    if not missing_paths:
        return 0

    vault = get_vault_path()

    confirmed_missing: list[str] = []

    for path in sorted(missing_paths):

        try:
            (vault / path).lstat()

        except FileNotFoundError:
            confirmed_missing.append(path)

    if not confirmed_missing:
        return 0

    async with AsyncSessionLocal() as db:

        async with db.begin():

            await db.execute(
                delete(Document)
                .where(
                    Document.user_id == user_id,
                    Document.path.in_(confirmed_missing)
                )
            )

    for path in confirmed_missing:
        print(f"Removed from index: {path}")

    return len(confirmed_missing)


async def index_vault(
    force: bool = False,
    prune: bool = False,
    documents: list[VaultDocument] | None = None
) -> None:

    user_id = settings.local_user_id

    if documents is None:
        documents = await asyncio.to_thread(
            load_documents
        )

    existing = await get_index_state(user_id)

    indexed = 0
    skipped = 0
    removed = 0

    print(f"Found {len(documents)} vault documents.")

    current_paths = {
        document.path
        for document in documents
    }

    for document in documents:

        content_hash = calculate_hash(
            document.content
        )

        previous = existing.get(document.path)

        if previous is not None and not force:

            old_hash, chunk_count, outdated_count = previous

            expected_chunks = bool(
                document.content.strip()
            )

            if (
                old_hash == content_hash
                and outdated_count == 0
                and (chunk_count > 0) == expected_chunks
            ):

                print(f"Skipping: {document.path}")

                skipped += 1

                continue

        print(f"Indexing: {document.path}")

        chunks = chunk_text(
            document.content
        )

        embeddings = await embed_chunks(chunks)

        await replace_document(
            user_id=user_id,
            source=document,
            content_hash=content_hash,
            chunks=chunks,
            embeddings=embeddings
        )

        indexed += 1

        print(f"Stored {len(chunks)} chunks.")

    missing_paths = (
        set(existing.keys()) - current_paths
    )

    if missing_paths:

        print("\nDocuments missing from vault:")

        for path in sorted(missing_paths):
            print(f"  {path}")

        if prune and documents:

            removed = await prune_missing_documents(
                user_id,
                missing_paths
            )

        elif prune:
            print(
                "Refusing to prune an entirely empty vault."
            )

        else:
            print(
                "Use --prune to remove missing documents "
                "from the index."
            )

    print("\nIndexing complete.")
    print(f"Indexed: {indexed}")
    print(f"Skipped: {skipped}")
    print(f"Removed: {removed}")
