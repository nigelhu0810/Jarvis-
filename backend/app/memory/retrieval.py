import json
import re

from dataclasses import dataclass

from sqlalchemy import select, func, literal_column
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database.connection import AsyncSessionLocal
from app.database.models import Document, DocumentChunk

from app.memory.embeddings import embed_text
from app.memory.chunking import count_tokens, chunk_text
from app.memory.learned import retrieve_personal_memories


SEARCH_CANDIDATES = 10
TOP_K = 5
MIN_SIMILARITY = 0.30
MAX_CONTEXT_TOKENS = 2500
RRF_K = 60

@dataclass(frozen=True)
class RetrievedChunk:

    chunk_id: int
    document_id: int
    path: str   
    title: str
    chunk_index:int
    content: str
    score: float

async def semantic_search(
    db: AsyncSession,
    user_id: int,
    query_embedding: list[float],
    limit: int = SEARCH_CANDIDATES
) -> list[RetrievedChunk]:

    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    )

    statement = (
        select(
            DocumentChunk.id.label("chunk_id"),
            DocumentChunk.document_id,
            Document.path,
            Document.title,
            DocumentChunk.chunk_index,
            DocumentChunk.content,
            distance.label("distance")
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .where(
            Document.user_id == user_id,
            DocumentChunk.embedding_model
            == settings.openai_embedding_model,
            distance <= 1.0 - MIN_SIMILARITY
        )
        .order_by(distance.asc(), DocumentChunk.id)
        .limit(limit)
    )

    result = await db.execute(statement)

    return [
        RetrievedChunk(
            chunk_id=row.chunk_id,
            document_id=row.document_id,
            path=row.path,
            title=row.title,
            chunk_index=row.chunk_index,
            content=row.content,
            score=1.0 - float(row.distance)
        )
        for row in result.all()
    ]


STOP_WORDS = {
    "i", "me", "my", "mine",
    "you", "your", "what", "which",
    "where", "when", "why", "how",
    "is", "am", "are", "was", "were",
    "the", "a", "an", "to", "of",
    "in", "on", "for", "and", "or",
    "can", "could", "would", "do",
    "does", "did", "tell", "about",
    "please", "currently"
}


def build_keyword_query(query: str) -> str:

    words = re.findall(
        r"[^\W_]+",
        query.casefold()
    )

    terms = list(dict.fromkeys(
        word for word in words
        if word not in STOP_WORDS
        and len(word) > 1
    ))

    terms = terms[:12]

    return " OR ".join(
        f'"{term}"'
        for term in terms
    )

async def keyword_search(
    db: AsyncSession,
    user_id: int,
    query: str,
    limit: int = SEARCH_CANDIDATES
) -> list[RetrievedChunk]:

    keyword_query = build_keyword_query(query)

    if not keyword_query:
        return []

    config = literal_column("'simple'")

    searchable_text = func.concat(
        Document.title,
        " ",
        Document.path,
        " ",
        DocumentChunk.content
    )

    search_vector = func.to_tsvector(
        config,
        searchable_text
    )

    search_query = func.websearch_to_tsquery(
        config,
        keyword_query
    )

    rank = func.ts_rank_cd(
        search_vector,
        search_query
    )

    statement = (
        select(
            DocumentChunk.id.label("chunk_id"),
            DocumentChunk.document_id,
            Document.path,
            Document.title,
            DocumentChunk.chunk_index,
            DocumentChunk.content,
            rank.label("rank")
        )
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .where(
            Document.user_id == user_id,
            search_vector.op("@@")(search_query)
        )
        .order_by(rank.desc(), DocumentChunk.id)
        .limit(limit)
    )

    result = await db.execute(statement)

    return [
        RetrievedChunk(
            chunk_id=row.chunk_id,
            document_id=row.document_id,
            path=row.path,
            title=row.title,
            chunk_index=row.chunk_index,
            content=row.content,
            score=float(row.rank)
        )
        for row in result.all()
    ]

def merge_rankings(
    semantic_results: list[RetrievedChunk],
    keyword_results: list[RetrievedChunk],
    top_k: int = TOP_K
) -> list[RetrievedChunk]:

    scores: dict[int, float] = {}

    chunks: dict[int, RetrievedChunk] = {}

    for results in (
        semantic_results,
        keyword_results
    ):

        for rank, chunk in enumerate(
            results,
            start=1
        ):

            chunk_id = chunk.chunk_id

            chunks[chunk_id] = chunk

            scores[chunk_id] = (
                scores.get(chunk_id, 0.0)
                + 1.0 / (RRF_K + rank)
            )

    ranked_ids = sorted(
        scores,
        key=lambda chunk_id: (
            -scores[chunk_id],
            chunk_id
        )
    )

    merged: list[RetrievedChunk] = []

    for chunk_id in ranked_ids[:top_k]:

        chunk = chunks[chunk_id]

        merged.append(
            RetrievedChunk(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                path=chunk.path,
                title=chunk.title,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                score=scores[chunk_id]
            )
        )

    return merged


async def retrieve_knowledge(
    user_id: int,
    query: str,
    query_embedding: list[float] | None = None,
) -> list[RetrievedChunk]:

    query = query.strip()

    if not query:
        return []

    # Bound the size of unusually long retrieval queries.
    search_chunks = chunk_text(query)

    if not search_chunks:
        return []

    search_query = search_chunks[0]

    # Generate the embedding before opening a DB session.
    if query_embedding is None:
        query_embedding = await embed_text(
            search_query
        )

    async with AsyncSessionLocal() as db:

        semantic_results = await semantic_search(
            db=db,
            user_id=user_id,
            query_embedding=query_embedding
        )

        keyword_results = await keyword_search(
            db=db,
            user_id=user_id,
            query=search_query
        )

    return merge_rankings(
        semantic_results=semantic_results,
        keyword_results=keyword_results
    )

def format_context(
    chunks: list[RetrievedChunk]
) -> str:

    notes: list[dict] = []

    for chunk in chunks:

        note = {
            "source": chunk.path,
            "title": chunk.title,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content
        }

        candidate = json.dumps(
            {
                "status": "ok",
                "notes": notes + [note]
            },
            ensure_ascii=False
        )

        if count_tokens(candidate) > MAX_CONTEXT_TOKENS:
            continue

        notes.append(note)

    return json.dumps(
        {
            "status": "ok",
            "notes": notes
        },
        ensure_ascii=False
    )

async def build_knowledge_context(
    user_id: int, 
    query: str
) -> str:
    query_chunks = chunk_text(query)

    if not query_chunks:
        return format_context([])

    query_embedding = await embed_text(query_chunks[0])

    chunks = await retrieve_knowledge(
        user_id=user_id,
        query=query,
        query_embedding=query_embedding
    )

    context = json.loads(format_context(chunks))

    context["personal_memories"] = []

    if settings.personal_memory_enabled:

        memories = await retrieve_personal_memories(
            user_id=user_id,
            query_embedding=query_embedding
        )

        for memory in memories:

            candidate = (
                context["personal_memories"] + [memory]
            )

            if count_tokens(
                json.dumps(
                    candidate,
                    ensure_ascii=False
                )
            ) > 800:
                continue

            context["personal_memories"].append(memory)

    return json.dumps(
        context,
        ensure_ascii=False
    )