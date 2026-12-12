import argparse
import asyncio
import logging

from app.database.connection import engine
from app.memory.watcher import watch_vault


async def main(prune: bool):

    try:

        await watch_vault(
            prune=prune
        )

    finally:
        await engine.dispose()


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    parser = argparse.ArgumentParser(
        description="Automatically synchronize the Obsidian vault."
    )

    parser.add_argument(
        "--prune",
        action="store_true",
        help="Automatically remove missing notes from the index."
    )

    args = parser.parse_args()

    try:

        asyncio.run(
            main(args.prune)
        )

    except KeyboardInterrupt:

        print("\nVault watcher stopped.")