"""Check the configuration. Add --live to send one small request to Gemini."""

import sys

from text_to_sql.config import load_settings
from text_to_sql.llm import get_llm

settings = load_settings()
print("Model:", settings.gemini_model)
print("Gemini key set:", "yes" if settings.gemini_api_key else "NO")

if "--live" in sys.argv:
    reply = get_llm(settings).invoke("Reply with the single word: ready")
    print("Gemini replied:", reply.text)
