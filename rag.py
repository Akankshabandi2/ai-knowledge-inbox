from app import vectorstore, llm
from app.logging_config import get_logger

log = get_logger("rag")


def answer_question(question: str, top_k: int) -> dict:
    top_chunks = vectorstore.retrieve(question, top_k)
    log.info("retrieved_chunks", extra={"question": question, "chunk_count": len(top_chunks)})

    answer, answered_by = llm.generate_answer(question, top_chunks)

    sources = [
        {
            "item_id": c["item_id"],
            "chunk_id": c["chunk_id"],
            "title": c["title"],
            "source": c["source"],
            "snippet": (c["text"][:280] + "…") if len(c["text"]) > 280 else c["text"],
            "score": round(c["score"], 4),
        }
        for c in top_chunks
    ]
    return {"answer": answer, "sources": sources, "answered_by": answered_by}
