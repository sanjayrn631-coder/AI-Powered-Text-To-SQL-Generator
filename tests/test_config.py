import pytest

from text_to_sql.config import DEFAULT_MODEL, load_settings
from text_to_sql.llm import get_llm


def test_defaults():
    settings = load_settings({})
    assert settings.gemini_model == DEFAULT_MODEL
    assert settings.cache_ttl == 3600


def test_model_can_be_overridden():
    assert load_settings({"GEMINI_MODEL": "other"}).gemini_model == "other"


@pytest.mark.parametrize("value", ["abc", "0", "-5"])
def test_invalid_cache_ttl(value):
    with pytest.raises(ValueError):
        load_settings({"CACHE_TTL": value})


def test_missing_key_is_reported():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        get_llm(load_settings({}))


def test_secrets_are_hidden():
    settings = load_settings({"GEMINI_API_KEY": "secret-value"})
    assert "secret-value" not in repr(settings)


def test_model_object_is_created_without_network():
    assert get_llm(load_settings({"GEMINI_API_KEY": "dummy"})) is not None
