from app.schemas.live import TranscriptFragment
from app.agent.llm import ChatTurn


def group_fragments(
    fragments: list[TranscriptFragment]
) -> list[ChatTurn]:

    unique = {}

    for fragment in fragments:

        if fragment.end_ms < fragment.start_ms:
            continue

        if fragment.event_id not in unique:

            unique[fragment.event_id] = fragment

    ordered = sorted(
        unique.values(),
        key=lambda fragment: (
            fragment.start_ms,
            fragment.end_ms
        )
    )

    turns: list[ChatTurn] = []

    for fragment in ordered:

        if not fragment.delta:
            continue

        if (
            turns
            and turns[-1]["role"] == fragment.role
        ):

            turns[-1]["content"] += fragment.delta

        else:

            turns.append({
                "role": fragment.role,
                "content": fragment.delta
            })

    return [
        {
            "role": turn["role"],
            "content": turn["content"].strip()
        }
        for turn in turns
        if turn["content"].strip()
    ]