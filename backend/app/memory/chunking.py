import tiktoken


MAX_CHUNK_TOKENS = 500
CHUNK_CHARACTERS = 1800
OVERLAP_CHARACTERS = 200

encoding = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:

    return len(encoding.encode_ordinary(text))


def chunk_text(text: str) -> list[str]:

    text = text.strip()

    if not text:
        return []

    chunks: list[str] = []

    start = 0

    while start < len(text):

        end = min(
            start + CHUNK_CHARACTERS,
            len(text)
        )

        # Reduce the window if it exceeds our token limit.
        while count_tokens(text[start:end]) > MAX_CHUNK_TOKENS:

            end = start + max(
                1,
                (end - start) * 3 // 4
            )

        # Prefer natural text boundaries.
        if end < len(text):

            midpoint = start + (end - start) // 2

            boundary = text.rfind(
                "\n\n",
                midpoint,
                end
            )

            if boundary == -1:
                boundary = text.rfind(
                    "\n",
                    midpoint,
                    end
                )

            if boundary == -1:
                boundary = text.rfind(
                    " ",
                    midpoint,
                    end
                )

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        # Preserve some context without preventing progress.
        overlap = min(
            OVERLAP_CHARACTERS,
            (end - start) // 4
        )

        start = end - overlap

    return chunks