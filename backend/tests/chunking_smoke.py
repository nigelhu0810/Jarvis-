from app.memory.chunking import (
    chunk_text,
    count_tokens,
    MAX_CHUNK_TOKENS
)


def main():

    content = "\n\n".join(
        f"Section {i}\n"
        "Distributed systems coordinate multiple computers "
        "to perform computation across a network. "
        "Communication, fault tolerance and consistency "
        "are important design considerations."
        for i in range(100)
    )

    chunks = chunk_text(content)

    print(f"Original characters: {len(content)}")
    print(f"Original tokens: {count_tokens(content)}")
    print(f"Number of chunks: {len(chunks)}")

    for index, chunk in enumerate(chunks):

        tokens = count_tokens(chunk)

        print(f"\nChunk {index}")
        print(f"Characters: {len(chunk)}")
        print(f"Tokens: {tokens}")
        print(f"Start: {chunk[:80]}")
        print(f"End: {chunk[-80:]}")

        assert tokens <= MAX_CHUNK_TOKENS
        assert chunk.strip()

    assert chunk_text("") == []
    assert chunk_text("   ") == []
    assert chunk_text("Hello JARVIS.") == [
        "Hello JARVIS."
    ]

    # Test multilingual text.
    chinese_chunks = chunk_text(
        "分布式系统和人工智能研究。" * 1000
    )

    assert chinese_chunks

    assert all(
        count_tokens(chunk) <= MAX_CHUNK_TOKENS
        for chunk in chinese_chunks
    )

    print("\nAll chunking tests passed.")


if __name__ == "__main__":
    main()