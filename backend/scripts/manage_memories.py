import argparse
import asyncio

from sqlalchemy import select, delete

from app.config import settings

from app.database.connection import (
    AsyncSessionLocal,
    engine
)

from app.database.models import Memory


async def main(delete_id: int | None):

    user_id = settings.local_user_id

    try:

        async with AsyncSessionLocal() as db:

            if delete_id is not None:

                async with db.begin():

                    result = await db.execute(
                        delete(Memory)
                        .where(
                            Memory.user_id == user_id,
                            Memory.id == delete_id
                        )
                        .returning(Memory.id)
                    )

                    removed = result.scalar_one_or_none()

                if removed is not None:
                    print(f"Deleted memory {removed}.")
                else:
                    print("Memory not found.")

                return

            statement = (
                select(
                    Memory.id,
                    Memory.key,
                    Memory.category,
                    Memory.content,
                    Memory.updated_at
                )
                .where(Memory.user_id == user_id)
                .order_by(Memory.id)
            )

            result = await db.execute(statement)

            for row in result.all():

                print(f"\nID: {row.id}")
                print(f"Key: {row.key}")
                print(f"Category: {row.category}")
                print(f"Content: {row.content}")
                print(f"Updated: {row.updated_at}")
                print("-" * 50)

    finally:
        await engine.dispose()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--delete",
        type=int,
        default=None
    )

    args = parser.parse_args()

    asyncio.run(main(args.delete))