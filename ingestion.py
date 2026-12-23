"""
Turns raw input (a pasted note, or a URL) into (title, text) ready to chunk.
URL fetching happens server-side so the frontend never needs CORS access to
arbitrary third-party sites.
"""
import requests
from bs4 import BeautifulSoup
from fastapi import HTTPException
from app.config import settings
from app.logging_config import get_logger

log = get_logger("ingestion")


class IngestionError(HTTPException):
    """Raised for problems ingesting content; carries a real HTTP status code."""


def fetch_url_content(url: str) -> tuple[str, str]:
    """Returns (title, cleaned_text). Raises IngestionError on failure."""
    if not (url.startswith("http://") or url.startswith("https://")):
        raise IngestionError(status_code=422, detail="URL must start with http:// or https://")

    try:
        response = requests.get(
            url,
            timeout=settings.URL_FETCH_TIMEOUT_SECONDS,
            headers={"User-Agent": "ai-knowledge-inbox/0.1"},
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        log.warning("url_fetch_timeout", extra={"url": url})
        raise IngestionError(status_code=504, detail=f"Timed out fetching {url}")
    except requests.exceptions.RequestException as exc:
        log.warning("url_fetch_failed", extra={"url": url, "error": str(exc)})
        raise IngestionError(status_code=502, detail=f"Could not fetch {url}: {exc}")

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else url
    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)

    if not cleaned:
        raise IngestionError(status_code=422, detail=f"No extractable text content at {url}")

    return title, cleaned[: settings.MAX_CONTENT_CHARS]


def prepare_note(content: str) -> tuple[str | None, str]:
    title = content[:60] + ("…" if len(content) > 60 else "")
    return title, content[: settings.MAX_CONTENT_CHARS]
