"""
"Vector store" here just means: embeddings live as a JSON column on the
`chunks` table in SQLite, and retrieval is brute-force cosine similarity in
Python. For a single user with a few hundred/thousand chunks this is plenty
fast and avoids standing up Pinecone/pgvector/FAISS for a take-home. See
README for what changes at scale.

The one subtlety: the TF-IDF fallback's vocabulary depends on the *whole*
corpus, so every new ingest refits the vectorizer and re-embeds every chunk,
not just the new ones. The OpenAI provider has no such coupling - each chunk
is embedded independently and only the new rows are touched.
"""
import json
from app.config import settings
from app.logging_config import get_logger
from app import database
from app.embeddings import get_embedding_provider, cosine_similarity, TfidfEmbeddingProvider

log = get_logger("vectorstore")

_provider = None


def get_provider():
    global _provider
    if _provider is None:
        _provider = get_embedding_provider()
        if isinstance(_provider, TfidfEmbeddingProvider):
            _provider.fit(database.all_chunk_texts())
    return _provider


def embed_new_item_chunks(chunk_ids: list[int], chunk_texts: list[str]) -> None:
    provider = get_provider()

    if isinstance(provider, TfidfEmbeddingProvider):
        # Vocabulary may have changed -> refit over everything, re-embed everything.
        provider.fit(database.all_chunk_texts())
        with database.db_cursor() as cur:
            cur.execute(
                "SELECT id, text FROM chunks ORDER BY id"
            )
            rows = cur.fetchall()
        all_ids = [r["id"] for r in rows]
        all_texts = [r["text"] for r in rows]
        vectors = provider.embed_texts(all_texts)
        for chunk_id, vector in zip(all_ids, vectors):
            database.set_chunk_embedding(chunk_id, vector)
        log.info("reembedded_full_corpus", extra={"chunk_count": len(all_ids), "provider": provider.name})
    else:
        vectors = provider.embed_texts(chunk_texts)
        for chunk_id, vector in zip(chunk_ids, vectors):
            database.set_chunk_embedding(chunk_id, vector)
        log.info("embedded_new_chunks", extra={"chunk_count": len(chunk_ids), "provider": provider.name})


def retrieve(question: str, top_k: int) -> list[dict]:
    provider = get_provider()
    query_vector = provider.embed_texts([question])[0]

    rows = database.all_chunks_with_embeddings()
    scored = []
    for row in rows:
        vector = json.loads(row["embedding"])
        score = cosine_similarity(query_vector, vector)
        scored.append({
            "chunk_id": row["chunk_id"],
            "item_id": row["item_id"],
            "text": row["text"],
            "title": row["title"],
            "source": row["source"],
            "score": score,
        })

    scored.sort(key=lambda r: r["score"], reverse=True)
    return scored[:top_k]
