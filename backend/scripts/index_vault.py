import argparse
import asyncio

from app.database.connection import engine
from app.memory.indexing import index_vault

async def main(
    force: bool,
    prune: bool
):
    try:
        await index_vault(
            force=force,
            prune=prune
        )

    finally:
        await engine.dispose()

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Index the JARVIS Obsidian vault"
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate all document embeddings"
    )

    parser.add_argument(
        "--prune",
        action="store_true",
        help="Remove deleted documents from the index"
    )

    args = parser.parse_args()

    asyncio.run(main(
        force=args.force,
        prune=args.prune
    ))