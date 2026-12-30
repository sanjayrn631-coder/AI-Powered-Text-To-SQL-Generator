
import pytest

from text_to_sql.cache import RedisResponseCache
from text_to_sql.pipeline import TextToSQLPipeline
from text_to_sql.schemas import QueryResponse

from conftest import SCHEMA_TEXT, FakeGemini


class FakeRedis:
    def __init__(self):
        self.data = {}
        self.expirations = {}

    def get(self, key):
        return self.data.get(key)

    def setex(self, key, ttl, value):
        self.data[key] = value
        self.expirations[key] = ttl


def test_cache_key_changes_when_schema_changes():
    first = RedisResponseCache.make_key(
        "Show all users", "users(id INTEGER)"
    )
    second = RedisResponseCache.make_key(
        "Show all users", "users(id INTEGER, name TEXT)"
    )
    assert first != second


def test_cache_key_is_stable():
    first = RedisResponseCache.make_key(
        "Show all users", "users(id INTEGER)"
    )
    second = RedisResponseCache.make_key(
        "Show all users", "users(id INTEGER)"
    )
    assert first == second


def test_cache_stores_and_retrieves_response(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(
        "text_to_sql.cache.redis.Redis.from_url",
        lambda *args, **kwargs: fake_redis,
    )

    cache = RedisResponseCache("redis://localhost:6379/0", 120)
    response = QueryResponse(
        status="validated",
        sql_query="SELECT id FROM users",
        tables_used=["users"],
    )

    key = cache.make_key("Show users", "users(id INTEGER)")
    cache.set(key, response)

    retrieved = cache.get(key)

    assert retrieved == response
    assert fake_redis.expirations[key] == 120


def test_cache_does_not_store_gemini_errors(monkeypatch):
    fake_redis = FakeRedis()
    monkeypatch.setattr(
        "text_to_sql.cache.redis.Redis.from_url",
        lambda *args, **kwargs: fake_redis,
    )

    cache = RedisResponseCache("redis://localhost:6379/0", 120)
    key = cache.make_key("Show users", "users(id INTEGER)")

    cache.set(key, QueryResponse(
        status="error",
        reason="Temporary Gemini failure",
    ))

    assert cache.get(key) is None


def test_cache_read_failure_falls_back(monkeypatch):
    class BrokenRedis:
        def get(self, key):
            raise ConnectionError("Redis unavailable")

    monkeypatch.setattr(
        "text_to_sql.cache.redis.Redis.from_url",
        lambda *args, **kwargs: BrokenRedis(),
    )

    cache = RedisResponseCache("redis://localhost:6379/0", 120)

    assert cache.get("test-key") is None


class MemoryCache:
    def __init__(self):
        self.data = {}

    @staticmethod
    def make_key(question, schema):
        return RedisResponseCache.make_key(question, schema)

    def get(self, key):
        return self.data.get(key)

    def set(self, key, response):
        if response.status != "error":
            self.data[key] = response


def test_repeated_question_uses_cache_without_calling_gemini():
    fake = FakeGemini()
    cache = MemoryCache()
    pipeline = TextToSQLPipeline(fake.runnable, cache=cache)

    first = pipeline.run(
        "Show the names of users older than 25.",
        SCHEMA_TEXT,
    )
    calls_after_first = len(fake.calls)

    second = pipeline.run(
        "Show the names of users older than 25.",
        SCHEMA_TEXT,
    )

    assert first.status == "validated"
    assert second == first
    assert len(fake.calls) == calls_after_first
