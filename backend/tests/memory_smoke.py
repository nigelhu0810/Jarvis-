import asyncio

from app.memory.extraction import extract_memories


async def main():

    tests = [
        "I prefer hints before solutions when practicing LeetCode.",
        "What is a binary search tree?",
        "I am hungry right now.",
        "My long-term goal is to work in distributed systems."
    ]

    for message in tests:

        memories = await extract_memories(
            message=message,
            existing_memories=[]
        )

        print(f"\nMessage: {message}")

        for memory in memories:
            print(memory.model_dump_json(indent=2))

        if not memories:
            print("No memories extracted.")

        print("-" * 50)

    updated = await extract_memories(
        message=(
            "My favorite programming language "
            "is C++ now, instead of Java."
        ),
        existing_memories=[
            {
                "key": "favorite_programming_language",
                "category": "preference",
                "content": (
                    "The user's favorite programming "
                    "language is Java."
                )
            }
        ]
    )

    print("\nUpdate test:")

    for memory in updated:
        print(memory.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())