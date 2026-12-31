# AI-Powered Text-to-SQL Generator and Query Validation Assistant

An AI-powered, schema-aware Natural Language-to-SQL application using Google Gemini, LangChain, SQLGlot and Gradio.

The application converts natural-language questions into SQL queries using the database schema supplied by the user. It validates generated SQL and applies read-only query restrictions before displaying the result.

**Important:** This project generates and validates SQL. It does not execute SQL against a live database.

## Features

- Natural-language-to-SQL generation using Google Gemini.
- Schema-aware table and column analysis.
- Structured response generation using Pydantic.
- SQL syntax and schema validation using SQLGlot.
- Read-only SQL guardrails.
- Clarification handling for unsupported or ambiguous questions.
- Gradio user interface.
- Redis response caching with graceful fallback.
- Langfuse integration for LLM observability and tracing.
- Deterministic SQL validation evaluation.
- Automated unit and integration tests.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| LLM | Google Gemini |
| LLM Framework | LangChain |
| User Interface | Gradio |
| SQL Validation | SQLGlot |
| Data Validation | Pydantic |
| Caching | Redis |
| Observability | Langfuse |
| Testing | Pytest |

## Requirements

- Python 3.12 or later
- Google Gemini API key
- Internet connection for Gemini API access
- Redis-compatible service for caching (optional)
- Langfuse credentials for tracing (optional)

## Windows PowerShell Installation

Clone the repository:

```powershell
git clone https://github.com/sanjayrn631-coder/AI-Powered-Text-To-SQL-Generator.git
cd AI-Powered-Text-To-SQL-Generator
```

Create and activate a virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
```

Create the environment file:

```powershell
Copy-Item .env.example .env
notepad .env
```

Configure your own credentials in `.env`:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_BASE_URL=https://cloud.langfuse.com

REDIS_URL=redis://localhost:6379/0
CACHE_TTL=3600

LOG_LEVEL=INFO
```

Keep all actual credentials private. Never commit `.env` to GitHub.

## Run the Application

Start the Gradio application:

```powershell
python main.py
```

Open the local application:

http://127.0.0.1:7860

The current application configuration uses `share=False`, so this is a local address, not a public deployment URL.

## Example Input

Question:

```text
Show the names of users older than 25
```

Schema:

```text
users(id INTEGER, name TEXT, age INTEGER, city TEXT)
```

Expected SQL:

```sql
SELECT name FROM users WHERE age > 25
```

## Example Schema

```text
customers(id INTEGER, name TEXT, city TEXT)
orders(id INTEGER, customer_id INTEGER, amount REAL, order_date TEXT)
```

Example question:

```text
Show the total order amount for each customer name
```

## Redis Caching

The application includes a Redis response cache.

- Uses a SHA-256 cache key based on the question and schema.
- Supports configurable cache expiration.
- Stores structured query responses.
- Handles Redis connection failures through graceful fallback.

A Redis-compatible service must be running for actual Redis caching.

## Langfuse Observability

The project integrates Langfuse with LangChain callbacks to support LLM tracing.

Configure the following environment variables:

- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_BASE_URL`

Tracing is optional when credentials are not configured.

## Evaluation

Run the deterministic SQL validation evaluation:

```powershell
python scripts/run_evaluation.py
```

The evaluation checks SQL validation decisions against a predefined test dataset.

Previously recorded evaluation:

| Metric | Result |
|---|---:|
| Total cases | 10 |
| Passed | 10 |
| Failed | 0 |
| Accuracy | 100% |
| False accepts | 0 |
| False rejections | 0 |

**Evaluation limitation:** The 100% result measures performance on this 10-case SQL validation dataset. It does not represent 100% natural-language-to-SQL semantic accuracy.

The generated report is saved at:

`evaluation/latest_report.json`

## Run Automated Tests

```powershell
python -m pytest -q
```

Previously verified test result:

`104 passed`

## Command-Line Usage

```powershell
python scripts/ask.py "Show all users" "users(id INTEGER, name TEXT)"
```

## Project Structure

```text
text-to-sql-generator/
├── evaluation/
├── notebooks/
├── scripts/
├── src/
│   └── text_to_sql/
│       ├── analysis.py
│       ├── api.py
│       ├── cache.py
│       ├── config.py
│       ├── evaluation.py
│       ├── guardrails.py
│       ├── llm.py
│       ├── observability.py
│       ├── pipeline.py
│       ├── preprocessing.py
│       ├── prompts.py
│       ├── schemas.py
│       ├── sql_generator.py
│       ├── ui.py
│       └── validator.py
├── tests/
├── .env.example
├── .gitignore
├── main.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Important Limitations

- SQL is generated and validated but is not executed against a live database.
- A validated result means it passed the implemented validation and read-only checks; semantic correctness still requires review.
- Evaluation currently focuses on deterministic SQL validation.
- The current Gradio configuration is local and has not yet been publicly deployed.
- `api.py` is a placeholder; the current user interface uses Gradio.

## Author

Sanjay Kumar R N

GitHub: https://github.com/sanjayrn631-coder
