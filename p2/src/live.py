"""In-process watcher hosted by the API (Parts 2 and 3).

Shares the single qdrant_client and embedder of p2.src.config with the rest of
the API; no second Qdrant client and no control files / IPC.
"""

from pathlib import Path

from p1.src.indexer import Indexer
from p1.src.watcher import Watcher

from p2.src import embedder
from p2.src.config import qdrant_client, COLLECTION, TARGET_PATH


class Live:
    def __init__(self):
        self.indexer: Indexer | None = None
        self.watcher: Watcher | None = None

    def start(self) -> None:
        if self.watcher is not None:
            return
        target = Path(TARGET_PATH).resolve()
        if not target.is_dir():
            raise RuntimeError(f"TARGET_PATH is not a directory: {target}")
        indexer = Indexer(
            client=qdrant_client,
            embedder=embedder.model(),
            target_root=target,
            collection=COLLECTION,
        )
        indexer.sync_path(str(target))
        watcher = Watcher(indexer=indexer, target_root=target, full_sync=0)
        watcher.start()
        self.indexer = indexer
        self.watcher = watcher

    def stop(self) -> None:
        if self.watcher is not None:
            self.watcher.stop()
        self.watcher = None
        self.indexer = None


live = Live()
