"""On-demand full reindex of the target (Parts 2 and 3)."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from p2.src.live import live

router = APIRouter()


@router.post("/reindex", status_code=202)
async def reindex():
	if live.watcher is None:
		return JSONResponse({"ok": False, "error": "watcher not running"}, status_code=503)
	return {"ok": True, "status": live.watcher.request_reindex()["status"]}


@router.get("/reindex/status")
async def reindex_status():
	if live.watcher is None:
		return JSONResponse({"ok": False, "error": "watcher not running"}, status_code=503)
	return live.watcher.last_status()
