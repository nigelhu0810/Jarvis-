from app.schemas.live import TranscriptFragment
from app.voice.transcripts import group_fragments


def main():

    fragments = [

        TranscriptFragment(
            event_id="event_2",
            role="user",
            delta=" my major?",
            start_ms=1300,
            end_ms=2000
        ),

        TranscriptFragment(
            event_id="event_1",
            role="user",
            delta="What is",
            start_ms=1000,
            end_ms=1300
        ),

        TranscriptFragment(
            event_id="event_3",
            role="assistant",
            delta="Electrical engineering.",
            start_ms=2500,
            end_ms=3500
        )
    ]

    # Deliberately add a duplicate.
    fragments.append(fragments[0])

    turns = group_fragments(fragments)

    print(turns)

    assert len(turns) == 2

    assert turns[0]["role"] == "user"

    assert turns[0]["content"] == "What is my major?"

    assert turns[1]["role"] == "assistant"

    assert turns[1]["content"] == "Electrical engineering."

    print("Transcript grouping tests passed.")


if __name__ == "__main__":
    main()