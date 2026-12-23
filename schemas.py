from enum import Enum
from pydantic import BaseModel, Field, field_validator


class SourceType(str, Enum):
    note = "note"
    url = "url"


class IngestRequest(BaseModel):
    source_type: SourceType
    content: str = Field(..., description="Note text, or a URL, depending on source_type.")

    @field_validator("content")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("content must not be blank")
        return v.strip()


class IngestResponse(BaseModel):
    item_id: int
    source_type: SourceType
    title: str | None
    chunk_count: int


class ItemSummary(BaseModel):
    id: int
    source_type: SourceType
    source: str | None
    title: str | None
    created_at: float
    char_count: int


class QueryRequest(BaseModel):
    question: str
    top_k: int = Field(default=4, ge=1, le=20)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("question must not be blank")
        return v.strip()


class SourceSnippet(BaseModel):
    item_id: int
    chunk_id: int
    title: str | None
    source: str | None
    snippet: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceSnippet]
    answered_by: str  # "openai" | "extractive-fallback"
