"""
Answer synthesis. Same pluggable pattern as embeddings:
  - with an OPENAI_API_KEY: retrieved chunks + question go to a chat model,
    which is asked to answer only from the given context.
  - without one: an "extractive" fallback that returns the single highest-
    scoring chunk as the answer verbatim, clearly labelled as such. This
    keeps /query usable (and honestly answerable) with zero paid services,
    which matters a lot for a reviewer running this cold.
"""
from app.config import settings
from app.logging_config import get_logger

log = get_logger("llm")

SYSTEM_PROMPT = (
    "You answer questions using ONLY the provided context snippets. "
    "If the context does not contain the answer, say so plainly instead of guessing. "
    "Keep answers concise and mention which source(s) you drew on."
)


def _build_context_block(chunks: list[dict]) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        label = c.get("title") or c.get("source") or f"item {c['item_id']}"
        parts.append(f"[{i}] ({label})\n{c['text']}")
    return "\n\n".join(parts)


def generate_answer(question: str, chunks: list[dict]) -> tuple[str, str]:
    """Returns (answer_text, answered_by)."""
    if not chunks:
        return ("I couldn't find anything relevant in your saved notes/URLs for that question.", "extractive-fallback")

    if settings.using_openai:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        context_block = _build_context_block(chunks)
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Context:\n{context_block}\n\nQuestion: {question}"},
                ],
                temperature=0.2,
            )
            return (response.choices[0].message.content.strip(), "openai")
        except Exception:
            log.exception("openai_chat_failed_falling_back_to_extractive")
            # fall through to extractive fallback below

    top = chunks[0]
    label = top.get("title") or top.get("source") or f"item {top['item_id']}"
    answer = (
        f"(No LLM configured - showing the closest matching excerpt from \"{label}\".)\n\n"
        f"{top['text']}"
    )
    return (answer, "extractive-fallback")
