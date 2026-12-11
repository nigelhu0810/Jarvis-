import asyncio
import math

from app.memory.embeddings import embed_texts


def cosine_similarity(
    a: list[float],
    b: list[float]
) -> float:

    if len(a) != len(b):
        raise ValueError("Vector dimensions differ.")

    dot_product = sum(
        x * y for x, y in zip(a, b)
    )

    norm_a = math.sqrt(
        sum(x * x for x in a)
    )

    norm_b = math.sqrt(
        sum(y * y for y in b)
    )

    if norm_a == 0 or norm_b == 0:
        raise ValueError("Zero-length vector.")

    return dot_product / (norm_a * norm_b)


async def main():

    texts = [
        "Distributed systems involve computers communicating over a network.",
        "Multiple networked machines work together to perform computation.",
        "Sushi is a Japanese dish made with seasoned rice."
    ]

    vectors = await embed_texts(texts)

    for text, vector in zip(texts, vectors):
        print(f"Text: {text}")
        print(f"Dimensions: {len(vector)}")
        print(f"First five values: {vector[:5]}")
        print("-" * 40)

    related = cosine_similarity(
        vectors[0],
        vectors[1]
    )

    unrelated = cosine_similarity(
        vectors[0],
        vectors[2]
    )

    print(f"Related similarity: {related:.4f}")
    print(f"Unrelated similarity: {unrelated:.4f}")

    print(
        "Related texts ranked higher:",
        related > unrelated
    )


if __name__ == "__main__":
    asyncio.run(main())