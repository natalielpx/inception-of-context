import logging, os, signal, sys, threading
from pathlib import Path

import p1.src.embedder as embedder
import p1.src.vectordb as vectordb
from p1.src.indexer import Indexer
from p1.src.watcher import Watcher


TARGET_PATH = os.environ.get("TARGET_PATH", "/workspace")
FULL_SYNC = 30

log = logging.getLogger("ioc")


def main() -> int:

	target = Path(TARGET_PATH).resolve()
	try:
		next(target.iterdir(), None)
	except NotADirectoryError:
		log.error("TARGET_PATH is not a directory: %s", target); return 1
	except OSError as err:
		log.error("cannot open TARGET_PATH %s: %s", target, err.strerror); return 1

	indexer = Indexer(
		client=vectordb.client(),
		embedder=embedder.model(),
		target_root=target
	)
	indexer.sync_path(target)

	watcher = Watcher(
		indexer=indexer,
		target_root=target,
		full_sync=FULL_SYNC
	)
	watcher.start()

	stop = threading.Event()
	signal.signal(signal.SIGTERM, lambda *_: stop.set())
	signal.signal(signal.SIGINT, lambda *_: stop.set())
	stop.wait()
	watcher.stop()
	return 0

if __name__ == '__main__':
	sys.exit(main())