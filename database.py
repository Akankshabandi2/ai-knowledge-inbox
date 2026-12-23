"""
Thin SQLite layer. Raw sqlite3 (not an ORM) on purpose: the schema is tiny and
an ORM would add indirection without buying much for a 2-table app. If this
grew past a handful of tables / needed migrations, Alembic + SQLAlchemy would
earn its keep (see README tradeoffs).
"""
import json
import sqlite3
import time
from contextlib import contextmanager
from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL CHECK(source_type IN ('note', 'url')),
    source TEXT,                -- original URL, or NULL for notes
    title TEXT,
    raw_content TEXT NOT NULL,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    embedding TEXT              -- JSON-encoded float list; NULL until embedded
);

CREATE INDEX IF NOT EXISTS idx_chunks_item_id ON chunks(item_id);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def db_cursor():
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    finally:
        conn.close()


def insert_item(source_type: str, source: str | None, title: str | None, raw_content: str) -> int:
    with db_cursor() as cur:
        cur.execute(
            "INSERT INTO items (source_type, source, title, raw_content, created_at) VALUES (?, ?, ?, ?, ?)",
            (source_type, source, title, raw_content, time.time()),
        )
        return cur.lastrowid


def insert_chunks(item_id: int, chunk_texts: list[str]) -> list[int]:
    with db_cursor() as cur:
        ids = []
        for idx, text in enumerate(chunk_texts):
            cur.execute(
                "INSERT INTO chunks (item_id, chunk_index, text, embedding) VALUES (?, ?, ?, NULL)",
                (item_id, idx, text),
            )
            ids.append(cur.lastrowid)
        return ids


def set_chunk_embedding(chunk_id: int, embedding: list[float]) -> None:
    with db_cursor() as cur:
        cur.execute(
            "UPDATE chunks SET embedding = ? WHERE id = ?",
            (json.dumps(embedding), chunk_id),
        )


def list_items() -> list[sqlite3.Row]:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM items ORDER BY created_at DESC")
        return cur.fetchall()


def get_item(item_id: int) -> sqlite3.Row | None:
    with db_cursor() as cur:
        cur.execute("SELECT * FROM items WHERE id = ?", (item_id,))
        return cur.fetchone()


def all_chunks_with_embeddings() -> list[sqlite3.Row]:
    """Every chunk that has an embedding, joined with its parent item's metadata."""
    with db_cursor() as cur:
        cur.execute(
            """
            SELECT chunks.id as chunk_id, chunks.item_id, chunks.chunk_index, chunks.text,
                   chunks.embedding, items.source_type, items.source, items.title
            FROM chunks
            JOIN items ON items.id = chunks.item_id
            WHERE chunks.embedding IS NOT NULL
            """
        )
        return cur.fetchall()


def all_chunk_texts() -> list[str]:
    """Used to (re)fit the local TF-IDF vectorizer over the full corpus."""
    with db_cursor() as cur:
        cur.execute("SELECT text FROM chunks")
        return [row["text"] for row in cur.fetchall()]
