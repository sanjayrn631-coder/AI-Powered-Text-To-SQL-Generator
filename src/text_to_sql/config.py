"""Application settings, read from environment variables or a local .env file."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class Settings:
    # repr=False keeps secrets out of logs and error messages
    gemini_api_key: str = field(repr=False)
    gemini_model: str
    langfuse_public_key: str = field(repr=False)
    langfuse_secret_key: str = field(repr=False)
    langfuse_base_url: str
    redis_url: str = field(repr=False)
    cache_ttl: int
    log_level: str


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build Settings. Pass `env` in tests to ignore the real environment."""
    if env is None:
        load_dotenv()
        env = os.environ

    def get(name: str, default: str = "") -> str:
        return env.get(name, "").strip() or default

    ttl_text = get("CACHE_TTL", "3600")
    if not ttl_text.isdecimal() or int(ttl_text) == 0:
        raise ValueError("CACHE_TTL must be a positive whole number of seconds.")

    return Settings(
        gemini_api_key=get("GEMINI_API_KEY"),
        gemini_model=get("GEMINI_MODEL", DEFAULT_MODEL),
        langfuse_public_key=get("LANGFUSE_PUBLIC_KEY"),
        langfuse_secret_key=get("LANGFUSE_SECRET_KEY"),
        langfuse_base_url=get("LANGFUSE_BASE_URL"),
        redis_url=get("REDIS_URL"),
        cache_ttl=int(ttl_text),
        log_level=get("LOG_LEVEL", "INFO").upper(),
    )
