from functools import lru_cache

from fastembed import TextEmbedding


def chunk_text(text: str, size: int = 400, overlap: int = 80) -> list[str]:
    step = size - overlap
    chunks = [text[i:i + size] for i in range(0, max(len(text) - overlap, 1), step)]
    return [c.strip() for c in chunks if c.strip()]


@lru_cache
def get_model() -> TextEmbedding:
    return TextEmbedding("BAAI/bge-small-en-v1.5")  # 384 dimensions


def embed_passages(texts: list[str]) -> list[list[float]]:
    return [v.tolist() for v in get_model().passage_embed(texts)]


def embed_query(text: str) -> list[float]:
    return next(iter(get_model().query_embed(text))).tolist()
