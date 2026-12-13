from app.agent.llm import generate_response

from app.agent.orchestrator import (
    load_chat_history,
    get_knowledge_context
)

from app.memory.chunking import count_tokens

from app.schemas.live import LiveDelegationRequest

from app.voice.transcripts import group_fragments


def bound_reply(
    reply: str,
    max_tokens: int = 350
) -> str:

    reply = reply.strip()

    if count_tokens(reply) <= max_tokens:
        return reply

    suffix = "\nFurther detail is available on request."

    while count_tokens(reply + suffix) > max_tokens:

        reply = reply[:len(reply) * 3 // 4]

    return reply.rstrip() + suffix


async def handle_live_delegation(
    user_id: int,
    payload: LiveDelegationRequest
) -> str:

    # Retrieve existing conversation history.

    saved_history = await load_chat_history(
        user_id=user_id,
        conversation_id=payload.conversation_id
    )

    # Allow a small timing tolerance for transcript fragments
    # around the delegation event.

    relevant_fragments = [
        fragment
        for fragment in payload.fragments
        if fragment.start_ms <= payload.offset_ms + 750
    ]

    live_turns = group_fragments(
        relevant_fragments
    )

    # Find the latest available user utterance.

    user_index = next(
        (
            index
            for index in range(
                len(live_turns) - 1,
                -1,
                -1
            )
            if live_turns[index]["role"] == "user"
        ),
        None
    )

    if user_index is None:

        return (
            "The user's request was not captured clearly. "
            "Please ask them to repeat it."
        )

    message = live_turns[user_index]["content"]

    history = (
        saved_history
        + live_turns[:user_index]
    )[-20:]

    # Include some earlier user context for short follow-ups.

    previous_user = next(
        (
            turn["content"]
            for turn in reversed(history)
            if turn["role"] == "user"
        ),
        ""
    )

    retrieval_query = message

    if len(message.split()) < 8 and previous_user:

        retrieval_query += (
            "\nPrevious context: "
            + previous_user[:1000]
        )

    knowledge_context = await get_knowledge_context(
        user_id=user_id,
        message=retrieval_query
    )

    reply = await generate_response(
        message=message,
        history=history,
        knowledge_context=knowledge_context,
        voice_mode=True
    )

    if not reply.strip():

        raise RuntimeError(
            "The reasoning model returned an empty answer."
        )

    return bound_reply(reply)