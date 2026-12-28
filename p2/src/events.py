"""Server-Sent Events stream of watcher activity (in-process subscription)."""

import asyncio, json, queue
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from p2.src.live import live

router = APIRouter()


async def _stream():
	watcher = live.watcher
	if watcher is None:
		yield 'event: error\ndata: {"error": "watcher not running"}\n\n'
		return
	q = watcher.subscribe()
	try:
		while True:
			try:
				event = await asyncio.to_thread(q.get, True, 1.0)
			except queue.Empty:
				yield ": keepalive\n\n"
				continue
			yield f"event: message\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
	except asyncio.CancelledError:
		raise
	finally:
		watcher.unsubscribe(q)


@router.get("/events")
async def events():
	return StreamingResponse(
		_stream(),
		media_type="text/event-stream",
		headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
	)
