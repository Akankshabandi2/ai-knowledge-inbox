import os
import pytest

os.environ["DB_PATH"] = "test_inbox.db"


@pytest.fixture()
def client():
    if os.path.exists("test_inbox.db"):
        os.remove("test_inbox.db")
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:
        yield c
    if os.path.exists("test_inbox.db"):
        os.remove("test_inbox.db")


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200


def test_ingest_note_and_query(client):
    r = client.post("/ingest", json={
        "source_type": "note",
        "content": "Akanksha has experience with FastAPI, Django, and React.",
    })
    assert r.status_code == 201
    body = r.json()
    assert body["chunk_count"] == 1

    r = client.get("/items")
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.post("/query", json={"question": "What backend frameworks are known?", "top_k": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["answered_by"] in ("openai", "extractive-fallback")
    assert len(body["sources"]) >= 1


def test_ingest_blank_note_rejected(client):
    r = client.post("/ingest", json={"source_type": "note", "content": "   "})
    assert r.status_code == 422


def test_ingest_malformed_url_rejected(client):
    r = client.post("/ingest", json={"source_type": "url", "content": "not-a-url"})
    assert r.status_code == 422


def test_query_before_any_ingestion_returns_400(client):
    """Fresh DB (via the `client` fixture), nothing ingested yet -> /query should 400, not crash."""
    r = client.post("/query", json={"question": "anything?"})
    assert r.status_code == 400
