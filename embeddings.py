"""
Embeddings behind a tiny interface so swapping providers never touches the
rest of the app.

  - OpenAIEmbeddingProvider: real semantic embeddings, used when OPENAI_API_KEY
    is set.
  - TfidfEmbeddingProvider: zero-dependency-on-external-API fallback so the
    whole app runs out of the box. It refits a TF-IDF vectorizer over the
    *entire* corpus on every ingest, which is O(n) in corpus size - fine for a
    single-user demo, not fine past a few thousand chunks (see README).

Both providers expose embed_texts(list[str]) -> list[list[float]], so
vectorstore.py never needs to know which one is active.
"""
from __future__ import annotations
import numpy as np
from app.config import settings
from app.logging_config import get_logger

log = get_logger("embeddings")


class TfidfEmbeddingProvider:
    name = "tfidf-fallback"

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        self._vectorizer_cls = TfidfVectorizer
        self._vectorizer = None

    def fit(self, corpus: list[str]) -> None:
        self._vectorizer = self._vectorizer_cls(stop_words="english", max_features=4096)
        if corpus:
            self._vectorizer.fit(corpus)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self._vectorizer is None:
            raise RuntimeError("TfidfEmbeddingProvider.fit() must be called before embed_texts()")
        matrix = self._vectorizer.transform(texts)
        return matrix.toarray().tolist()


class OpenAIEmbeddingProvider:
    name = "openai"

    def __init__(self) -> None:
        from openai import OpenAI
        self._client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=texts,
        )
        return [item.embedding for item in response.data]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.array(a), np.array(b)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def get_embedding_provider():
    if settings.using_openai:
        log.info("embedding_provider_selected", extra={"provider": "openai"})
        return OpenAIEmbeddingProvider()
    log.info("embedding_provider_selected", extra={"provider": "tfidf-fallback"})
    return TfidfEmbeddingProvider()
