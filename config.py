"""
Centralized configuration. All tunables come from environment variables so the
same code runs locally (no keys) and in a "real" deployment (with an OpenAI key).
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # If unset, the app falls back to a local TF-IDF embedding + extractive
    # answerer so the whole thing runs with zero paid dependencies.
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY") or None
    OPENAI_EMBEDDING_MODEL: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    OPENAI_CHAT_MODEL: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")

    DB_PATH: str = os.getenv("DB_PATH", "inbox.db")

    CHUNK_SIZE_CHARS: int = int(os.getenv("CHUNK_SIZE_CHARS", "800"))
    CHUNK_OVERLAP_CHARS: int = int(os.getenv("CHUNK_OVERLAP_CHARS", "120"))

    TOP_K_DEFAULT: int = int(os.getenv("TOP_K_DEFAULT", "4"))

    URL_FETCH_TIMEOUT_SECONDS: int = int(os.getenv("URL_FETCH_TIMEOUT_SECONDS", "10"))
    MAX_CONTENT_CHARS: int = int(os.getenv("MAX_CONTENT_CHARS", "200_000".replace("_", "")))

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @property
    def using_openai(self) -> bool:
        return bool(self.OPENAI_API_KEY)


settings = Settings()
