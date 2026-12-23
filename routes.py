from fastapi import APIRouter, HTTPException
from app import database, chunking, ingestion, vectorstore, rag
from app.schemas import (
    IngestRequest, IngestResponse, ItemSummary, QueryRequest, QueryResponse, SourceType,
)
from app.logging_config import get_logger

log = get_logger("routes")
router = APIRouter()


@router.post("/ingest", response_model=IngestResponse, status_code=201)
def ingest(payload: IngestRequest):
    if payload.source_type == SourceType.url:
        title, text = ingestion.fetch_url_content(payload.content)
        source = payload.content
    else:
        title, text = ingestion.prepare_note(payload.content)
        source = None

    item_id = database.insert_item(payload.source_type.value, source, title, text)

    chunk_texts = chunking.chunk_text(text)
    if not chunk_texts:
        raise HTTPException(status_code=422, detail="Content produced no usable chunks after cleaning")
    chunk_ids = database.insert_chunks(item_id, chunk_texts)

    vectorstore.embed_new_item_chunks(chunk_ids, chunk_texts)

    log.info("item_ingested", extra={
        "item_id": item_id, "source_type": payload.source_type.value, "chunk_count": len(chunk_ids),
    })

    return IngestResponse(
        item_id=item_id, source_type=payload.source_type, title=title, chunk_count=len(chunk_ids),
    )


@router.get("/items", response_model=list[ItemSummary])
def get_items():
    rows = database.list_items()
    return [
        ItemSummary(
            id=row["id"],
            source_type=row["source_type"],
            source=row["source"],
            title=row["title"],
            created_at=row["created_at"],
            char_count=len(row["raw_content"]),
        )
        for row in rows
    ]


@router.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest):
    if not database.all_chunk_texts():
        raise HTTPException(status_code=400, detail="No content has been ingested yet - add a note or URL first")
    result = rag.answer_question(payload.question, payload.top_k)
    return QueryResponse(**result)
