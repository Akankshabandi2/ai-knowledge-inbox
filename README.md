# AI Knowledge Inbox

Save notes/URLs, ask questions over them, get an answer with cited sources — a
minimal RAG app. FastAPI backend, React (Vite) frontend, SQLite storage.

Runs with **zero API keys** out of the box (local TF-IDF embeddings + an
extractive fallback "answerer"). Set `OPENAI_API_KEY` to upgrade to real
semantic embeddings + LLM-generated answers with no other code changes.

## Setup

**Backend**
```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env          # optionally add OPENAI_API_KEY here
uvicorn app.main:app --reload --port 8000
```

**Frontend** (separate terminal)
```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173, proxies API calls to :8000
```

**Tests**
```bash
cd backend
pip install pytest
pytest -q
```

## API

| Method | Path      | Body                                  | Notes |
|--------|-----------|----------------------------------------|-------|
| POST   | `/ingest` | `{source_type: "note"|"url", content}` | 201 + item id/chunk count. 422 on blank content or malformed URL; 502/504 on fetch failure. |
| GET    | `/items`  | –                                       | List of saved items + metadata. |
| POST   | `/query`  | `{question, top_k?}`                   | 400 if nothing ingested yet. Returns answer, sources, and `answered_by` (`openai` or `extractive-fallback`). |

## Design decisions & tradeoffs

**Chunking** — fixed 800-char windows with 120-char overlap, snapped to the
nearest word boundary. Simple and deterministic; no NLP dependency. The
overlap means a sentence near a boundary still appears whole in at least one
chunk. Tradeoff: it has no idea where a paragraph, sentence, or code block
ends, so structured content gets cut mid-unit. A production version would use
a recursive splitter (paragraph → sentence → hard limit, in that order).

**Embeddings & "vector store"** — a pluggable provider interface
(`app/embeddings.py`) with two implementations:
- **OpenAI** (`text-embedding-3-small`) when `OPENAI_API_KEY` is set — real
  semantic similarity.
- **TF-IDF fallback** (scikit-learn) otherwise — keyword-overlap similarity,
  no external calls needed. This is why the app works cold, with no signup.

Vectors are stored as a JSON column on the `chunks` SQLite table; retrieval is
brute-force cosine similarity in Python. For one user with a few hundred/
thousand chunks this is fast enough and avoids standing up Pinecone/pgvector/
FAISS for a take-home.

One real subtlety: TF-IDF's vocabulary depends on the *whole* corpus, so every
new ingest **refits the vectorizer and re-embeds every chunk**, not just the
new ones (`vectorstore.embed_new_item_chunks`). That's O(n) per ingest — fine
at this scale, a real bottleneck past a few thousand chunks. The OpenAI path
has no such coupling: each chunk is embedded independently and only new rows
are touched.

**Answer generation** — with an OpenAI key, retrieved chunks + question go to
`gpt-4o-mini` with a system prompt that forces it to answer only from context.
Without a key, the top-scoring chunk is returned verbatim, clearly labeled
"(No LLM configured…)". This keeps `/query` honestly answerable with zero paid
services — useful for a reviewer running this cold — rather than silently
degrading or erroring out.

**Storage** — raw sqlite3, not an ORM. The schema is two tables; an ORM would
add indirection without buying much here. Would reach for SQLAlchemy +
Alembic migrations if the schema grew or multi-process writes became a
concern.

**Error handling / debuggability** — structured JSON-line logs (stdlib
`logging` + a custom formatter, no structlog dependency) so every log line is
machine-parseable. A dedicated `IngestionError` (HTTPException subclass)
carries real status codes (422 malformed input, 502 fetch failed, 504 fetch
timeout) instead of everything collapsing into a 500. A catch-all handler logs
the stack trace server-side but returns a generic message to the client.

## What breaks at scale / production changes

- **Vector search**: brute-force cosine over every chunk, and a full
  re-embed on each ingest for the TF-IDF path. Past a few thousand chunks,
  swap in a real vector index (pgvector, FAISS, or a managed vector DB) and
  make ingestion incremental.
- **SQLite**: single-writer, same-machine only. Multi-user or multi-process
  needs Postgres.
- **Synchronous ingestion**: `/ingest` fetches the URL and computes
  embeddings inline, so a slow page or embedding call blocks the request.
  Production: push ingestion to a background queue (Celery/RQ/an async task)
  and let the client poll or get a webhook/websocket when it's done.
- **No auth**: single-user by design per the brief. Adding multi-user means
  per-user scoping on every table/query and real auth — intentionally out of
  scope here.
- **CORS is wide open** (`allow_origins=["*"]`) for local dev convenience;
  tighten to a real origin list before any deployment.
- **No rate limiting / request size caps** beyond `MAX_CONTENT_CHARS`; a
  public deployment would need both.
