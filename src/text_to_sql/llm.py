"""The single place where the Gemini model is created."""

from langchain.chat_models import init_chat_model

from text_to_sql.config import Settings, load_settings


def get_llm(settings: Settings | None = None):
    settings = settings or load_settings()
    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is missing. Add it to your .env file.")

    # No temperature: newer Gemini models deprecate the sampling settings.
    return init_chat_model(
        model=settings.gemini_model,
        model_provider="google_genai",
        api_key=settings.gemini_api_key,
        timeout=60,
        max_retries=2,
    )
