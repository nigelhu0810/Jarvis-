import asyncio 
import logging 

from app.memory.vault import (
    load_documents,
    VaultDocument
)

from app.memory.indexing import index_vault, calculate_hash

logger = logging.getLogger(__name__)

POLL_INTERVAL = 5.0  # seconds

def create_snapshot(documents: list[VaultDocument]) -> dict[str, str]:

    return {
        document.path: calculate_hash(document.content)
        for document in documents
    }

async def watch_vault(prune: bool = False) -> None:

    last_indexed: dict[str, str] | None = None

    previous_scan: dict[str, str] | None = None

    logger.info("Vault watcher started. Poll interval: %s seconds", POLL_INTERVAL)

    while True:

        try:

            documents = await asyncio.to_thread(load_documents)

            snapshot = create_snapshot(documents)

            if (snapshot == previous_scan and snapshot != last_indexed):

                logger.info("Stable vault change detected")

                await index_vault(prune=prune, documents=documents)

                last_indexed = snapshot

            previous_scan = snapshot

        except asyncio.CancelledError:
            raise

        except Exception:
            logger.exception("Vault synchronization failed")

            previous_scan = None

        await asyncio.sleep(POLL_INTERVAL)
