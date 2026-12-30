# AI-Powered Text-to-SQL Generator and Query Validation Assistant

A Gemini-powered, schema-aware natural-language-to-SQL assistant with a Gradio
local interface. Generated SQL is checked against the supplied schema and is
restricted to read-only retrieval. SQL is **not executed** against a database.

## Requirements
- Python 3.12+
- A Gemini API key

## Windows PowerShell setup

```powershell
cd "$HOME\Downloads\text-to-sql-gradio-complete\text-to-sql-generator"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

In `.env`, set `GEMINI_API_KEY` to your own key and confirm `GEMINI_MODEL`
is set to `gemini-3.5-flash-lite`. Never share or commit `.env`.

## Run the Gradio app

```powershell
python main.py
```

Open the local URL printed in the terminal (normally `http://127.0.0.1:7860`).
The app is configured with `share=False`, so it does not create a public link.

## Run tests

```powershell
python -m pytest -q
```

## Command-line workflow

```powershell
python scripts/ask.py "Show all users" "users(id INTEGER, name TEXT)"
```

## Example schemas
- `users(id INTEGER, name TEXT, age INTEGER, city TEXT)`
- `customers(id INTEGER, name TEXT, city TEXT)` and
  `orders(id INTEGER, customer_id INTEGER, amount REAL, order_date TEXT)`

## Important limitations
- The app generates and validates SQL; it does not connect to or execute against a
  live database.
- A `validated` result means the query passed the implemented read-only and
  schema checks. Review semantic correctness before using it.
- Redis caching, Langfuse tracing, evaluation metrics, and public deployment are
  not implemented in this package yet; they remain follow-up work.
