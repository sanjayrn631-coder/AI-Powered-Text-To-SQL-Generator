"""Langfuse tracing integration."""

import logging

from text_to_sql.config import load_settings

logger = logging.getLogger(__name__)


def get_langfuse_handler():
    """Return a Langfuse callback handler when credentials are configured."""

    settings = load_settings()

    if not all((
        settings.langfuse_public_key,
        settings.langfuse_secret_key,
        settings.langfuse_base_url,
    )):
        logger.info("Langfuse tracing is not configured.")
        return None

    try:
        from langfuse.langchain import CallbackHandler

        return CallbackHandler()

    except Exception as error:
        logger.warning(
            "Langfuse tracing unavailable: %s",
            type(error).__name__,
        )
        return None