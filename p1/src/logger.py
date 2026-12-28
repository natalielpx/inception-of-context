import json, logging, sys, os, threading, time
from pathlib import Path


LOG_FILE = Path(os.environ.get("LOG_FILE", "/ioc/events/events.jsonl"))
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
_LEVELS: dict[str, int] = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
}


logging.basicConfig(
	level=os.environ.get("LOG_LEVEL", "INFO"),
	format="%(asctime)s %(levelname)-5s [%(name)s] %(message)s",
	datefmt="%H:%M:%S",
	stream=sys.stdout
)
logging.getLogger("watchdog").setLevel(logging.WARNING)
log = logging.getLogger("watcher")

_log_lock = threading.Lock()


def make_event(kind: str, path: str, level: str = "info", **fields) -> dict:
	return {
		**fields,
		"ts": time.time(),
		"level": _LEVELS[level],
		"kind": kind,
		"path": path
	}


def write_event(event: dict) -> None:
	try:
		with _log_lock, LOG_FILE.open("a", encoding="utf-8") as f:
			f.write(json.dumps(event, ensure_ascii=False) + "\n")
	except OSError:
		log.warning("Failed to write to %s", LOG_FILE, exc_info=True)


def log_event(kind: str, path: str, level: str = "info", **fields) -> None:
	event = make_event(kind, path, level, **fields)
	write_event(event)
	log.log(event["level"], "%s %s %s", kind, path, fields)
