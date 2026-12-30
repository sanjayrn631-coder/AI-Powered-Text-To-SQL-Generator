"""Ask one question from the terminal. This calls Gemini.

python scripts/ask.py "Show all users" "users(id INTEGER, name TEXT)"
"""

import sys

from text_to_sql.pipeline import TextToSQLPipeline

if len(sys.argv) != 3:
    sys.exit('Usage: python scripts/ask.py "question" "table(column TYPE, ...)"')

print(TextToSQLPipeline().run(sys.argv[1], sys.argv[2]).model_dump_json(indent=2))
