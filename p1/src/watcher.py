import queue, threading, time
from pathlib import Path
from watchdog.events import FileSystemEventHandler
from watchdog.observers.polling import PollingObserver

from p1.src.files import is_included_dir, is_included_file
from p1.src.indexer import Indexer, SyncError
from p1.src.logger import log, make_event, write_event

EVENTS_IGNORED = ["opened", "closed_no_write"]
MAX_QUEUE = 256


class Watcher(FileSystemEventHandler):

	DELAY = 1.5
	WAIT = 0.3
	FULL_SYNC = 30


	def __init__(self, indexer: Indexer, target_root, full_sync: int = FULL_SYNC):
		self.indexer = indexer
		self.target_root = Path(target_root)
		self.full_sync = full_sync
		self.pending = {}  # path -> last event time
		self.lock = threading.Lock()
		self.observer = None
		self.stopped = threading.Event()
		self.subscribers: set[queue.Queue] = set()
		self._reindex = threading.Event()
		self._status_lock = threading.Lock()
		self._status = {"status": "idle"}


	# ==== Subscription / status ====

	def subscribe(self) -> queue.Queue:
		q: queue.Queue = queue.Queue(maxsize=MAX_QUEUE)
		with self.lock:
			self.subscribers.add(q)
		return q


	def unsubscribe(self, q: queue.Queue) -> None:
		with self.lock:
			self.subscribers.discard(q)


	def last_status(self) -> dict:
		with self._status_lock:
			return dict(self._status)


	def request_reindex(self) -> dict:
		self._set_status("queued")
		self._reindex.set()
		return self.last_status()


	def _set_status(self, status: str, **fields) -> None:
		with self._status_lock:
			self._status = {"status": status, **fields}


	def _emit(self, kind: str, path: str, level: str = "info", **fields) -> None:
		event = make_event(kind, path, level, **fields)
		write_event(event)
		log.log(event["level"], "%s %s %s", kind, path, fields)
		with self.lock:
			subs = list(self.subscribers)
		for q in subs:
			try:
				q.put_nowait(event)
			except queue.Full:
				try:
					q.get_nowait()
				except queue.Empty:
					pass
				try:
					q.put_nowait(event)
				except queue.Full:
					pass


	# Method defined by FileSystemEventHandler
	def on_any_event(self, e):
		# Ignore unwanted events
		if e.event_type in EVENTS_IGNORED:
			return
		if e.is_directory and e.event_type == "modified": # children report themselves
			return
		# Collect paths the event affects
		paths = [e.src_path]
		if e.event_type == "moved":
			paths.append(e.dest_path)
		# Add wanted path(s) to queue
		for path in paths:
			if e.is_directory and not is_included_dir(self.target_root, path):
				continue
			elif not is_included_file(self.target_root, path):
				continue
			self._emit(e.event_type, path)
			with self.lock:
				self.pending[path] = time.monotonic()


	def _ready_paths(self):
		now = time.monotonic()
		ready = []
		with self.lock:
			for path, last_event in list(self.pending.items()):
				if now - last_event > self.DELAY:
					del self.pending[path]
					ready.append(path)
		return ready


	def _sync_path(self, path: str):
		try:
			self.indexer.sync_path(path)
		except SyncError as e:
			for f, err in e.errors.items():
				self._emit("error", f, "error", msg=f"{type(err).__name__}: {err}")
		except Exception as e:
			self._emit("error", path, "error", msg=f"{type(e).__name__}: {e}")


	def _sync_ready_paths(self):
		for path in self._ready_paths():
			self._sync_path(path)


	def _run_reindex(self):
		self._set_status("running")
		try:
			self.indexer.sync_path(str(self.target_root))
		except Exception as e:
			msg = f"{type(e).__name__}: {e}"
			self._emit("reindex", str(self.target_root), "error", msg=msg)
			self._set_status("error", error=msg)
			return
		self._emit("reindex", str(self.target_root), status="done")
		self._set_status("done")


	def _run(self):
		last_full = time.monotonic()
		while not self.stopped.wait(self.WAIT):
			# Trigger synchronisation for changed files
			self._sync_ready_paths()
			# Trigger explicit full reindex on demand
			if self._reindex.is_set():
				self._reindex.clear()
				self._run_reindex()
				last_full = time.monotonic()
			# Trigger periodic full synchronisation (Part 1 only)
			elif self.full_sync and time.monotonic() - last_full >= self.full_sync:
				self._sync_path(str(self.target_root))
				last_full = time.monotonic()


	def start(self):
		self.stopped.clear()
		threading.Thread(target=self._run, daemon=True).start()
		self.observer = PollingObserver(timeout=1)
		self.observer.schedule(self, str(self.target_root), recursive=True)
		self.observer.start()


	def stop(self):
		self.stopped.set()
		if self.observer:
			self.observer.stop()
			self.observer.join(timeout=5)
