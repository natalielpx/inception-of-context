import os
from qdrant_client import QdrantClient, models

import p1.src.embedder as embedder


QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
COLLECTION = os.getenv("QDRANT_COLLECTION", "chunks")

_client: QdrantClient | None = None


def client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(
                host=QDRANT_HOST,
                port=QDRANT_PORT
            )
    return _client


def ensure_collection(db: QdrantClient | None = None, collection: str | None = None) -> None:
    db = db if db is not None else client()
    collection = collection or COLLECTION
    if not db.collection_exists(collection):
        db.create_collection(
            collection_name=collection,
            vectors_config=models.VectorParams(
                    size=embedder.get_dimension(),
                    distance=models.Distance.COSINE
                ),
        )
