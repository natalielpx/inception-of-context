from contextlib import asynccontextmanager
from fastapi import FastAPI

from p2.src.live import live
from p2.src.indexer import router as indexer_router
from p2.src.events import router as events_router
from p2.src.reindex import router as reindex_router
from p2.src.rag import router as rag_router
from p2.src.retriever import router as retriever_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    live.start()
    try:
        yield
    finally:
        live.stop()


app = FastAPI(lifespan=lifespan)

app.include_router(indexer_router)
app.include_router(events_router)
app.include_router(reindex_router)
app.include_router(rag_router)
app.include_router(retriever_router)
