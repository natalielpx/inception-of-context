import logging, os
from fastembed import TextEmbedding


EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "jinaai/jina-embeddings-v2-base-code")
CACHE_DIR = os.getenv("FASTEMBED_CACHE", "/ioc/cache/fastembed")

_model: TextEmbedding | None = None

log = logging.getLogger("embedder")


def _load(*, local_only: bool, lazy: bool = False) -> TextEmbedding:
    return TextEmbedding(
        model_name=EMBEDDING_MODEL,
        cache_dir=CACHE_DIR,
        local_files_only=local_only,
        lazy_load=lazy,
    )


def get_dimension() -> int:
	return TextEmbedding.get_embedding_size(EMBEDDING_MODEL)


def model() -> TextEmbedding:
	global _model
	if _model is None:
		_model = _load(local_only=True)
	return _model


def embed_query(text: str) -> list[float]:
    return next(model().query_embed(text)).tolist()
