import logging

from fastapi import HTTPException

from sqlalchemy import select

from sqlalchemy.dialects.postgresql import insert

from app.config import settings

from app.database.connection import AsyncSessionLocal

from app.database.models import (
    Conversation,
    Message,
    LiveArchive
)

from app.memory.learned import learn_from_message

from app.schemas.live import (
    LiveArchiveRequest,
    LiveArchiveResponse
)

from app.voice.transcripts import group_fragments


logger = logging.getLogger(__name__)


async def archive_live_session(
    user_id: int,
    payload: LiveArchiveRequest
) -> LiveArchiveResponse:

    turns = group_fragments(payload.fragments)

    async with AsyncSessionLocal() as db:

        async with db.begin():

            conversation = await db.scalar(
                select(Conversation)
                .where(
                    Conversation.id
                    == payload.conversation_id,

                    Conversation.user_id == user_id
                )
                .with_for_update()
            )

            if conversation is None:

                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found."
                )

            statement = (
                insert(LiveArchive)
                .values(
                    session_id=payload.session_id,
                    conversation_id=conversation.id,
                    fragments=[
                        fragment.model_dump()
                        for fragment in payload.fragments
                    ],
                    closure_confirmed=(
                        payload.closure_confirmed
                    ),
                    message_count=len(turns)
                )
                .on_conflict_do_nothing(
                    index_elements=["session_id"]
                )
                .returning(LiveArchive.session_id)
            )

            result = await db.execute(statement)

            inserted_id = result.scalar_one_or_none()

            if inserted_id is None:

                existing = await db.get(
                    LiveArchive,
                    payload.session_id
                )

                if (
                    existing is None
                    or existing.conversation_id
                    != conversation.id
                ):

                    raise HTTPException(
                        status_code=409,
                        detail="Session archive conflict."
                    )

                return LiveArchiveResponse(
                    saved=True,
                    already_saved=True,
                    message_count=existing.message_count
                )

            for turn in turns:

                db.add(
                    Message(
                        conversation_id=conversation.id,
                        role=turn["role"],
                        content=turn["content"]
                    )
                )

    # The conversation is now committed.
    # Memory extraction happens separately.

    learned = None

    if (
        settings.personal_memory_enabled
        and payload.learn
        and payload.closure_confirmed
    ):

        user_text = "\n".join(
            turn["content"]
            for turn in turns
            if turn["role"] == "user"
        )

        if user_text and len(user_text) <= 10000:

            try:

                learned = await learn_from_message(
                    user_id=user_id,
                    message=user_text
                )

            except Exception:

                logger.warning(
                    "Live memory extraction failed."
                )

    return LiveArchiveResponse(
        saved=True,
        already_saved=False,
        message_count=len(turns),
        learned=learned
    )