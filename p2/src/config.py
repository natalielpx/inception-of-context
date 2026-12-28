from qdrant_client import QdrantClient
import os
from ollama import AsyncClient

import p2.src.embedder as embedder

QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
TARGET_PATH = os.getenv("TARGET_PATH", "/workspace")

qdrant_client = QdrantClient(url=QDRANT_URL, timeout=5)
COLLECTION = os.getenv("QDRANT_COLLECTION", "chunks")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "jinaai/jina-embeddings-v2-base-code")

embedder.model()



OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
ollama = AsyncClient(host=OLLAMA_HOST, timeout=600)  # create once at module level
