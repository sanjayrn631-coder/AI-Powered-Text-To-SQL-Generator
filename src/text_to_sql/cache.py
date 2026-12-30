"""Redis response caching with graceful fallback when Redis is unavailable."""

import hashlib
import json
import logging

import redis

from text_to_sql.config import load_settings
from text_to_sql.schemas import QueryResponse

logger = logging.getLogger(__name__)


class RedisResponseCache:
    """Cache validated pipeline responses in Redis."""

    def __init__(self, redis_url: str, ttl: int):
        self.ttl = ttl
        self.client = (
            redis.Redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=0.2,
                socket_timeout=0.2,
            )
            if redis_url
            else None
        )

    @classmethod
    def from_env(cls):
        settings = load_settings()
        return cls(settings.redis_url, settings.cache_ttl)

    @staticmethod
    def make_key(question: str, schema: str) -> str:
        """Create a stable key that includes both question and schema."""
        content = json.dumps(
            {"question": question, "schema": schema},
            sort_keys=True,
        )
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return f"text-to-sql:{digest}"

    def get(self, key: str) -> QueryResponse | None:
        if self.client is None:
            return None

        try:
            value = self.client.get(key)
            if value is None:
                return None
            return QueryResponse.model_validate_json(value)
        except Exception as error:
            logger.warning("Redis cache read unavailable: %s", type(error).__name__)
            return None

    def set(self, key: str, response: QueryResponse) -> None:
        if self.client is None or response.status == "error":
            return

        try:
            self.client.setex(
                key,
                self.ttl,
                response.model_dump_json(),
            )
        except Exception as error:
            logger.warning("Redis cache write unavailable: %s", type(error).__name__)