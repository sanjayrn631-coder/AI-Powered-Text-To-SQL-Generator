"""Gradio interface. All checks happen in TextToSQLPipeline; this only displays."""

import logging
import threading
from collections.abc import Callable

import gradio as gr

from text_to_sql.pipeline import TextToSQLPipeline
from text_to_sql.schemas import QueryResponse

logger = logging.getLogger(__name__)

USERS = "users(id INTEGER, name TEXT, age INTEGER, city TEXT)"
SHOP = (
    "customers(id INTEGER, name TEXT, city TEXT)\n"
    "orders(id INTEGER, customer_id INTEGER, amount REAL, order_date TEXT)"
)
EXAMPLES = [
    ["Show the names of users older than 25", USERS],
    ["How many users are there in each city?", USERS],
    ["Show the total order amount for each customer name", SHOP],
    ["Show employee salaries", USERS],
    ["Delete all users", USERS],
]

# Fixed text only: nothing from the user or the model is placed in this HTML.
STATUS = {
    "ready": ("Ready", "Enter a schema and a question."),
    "validated": ("Validated", "Read-only and matches your schema. Check it answers your question."),
    "clarification_required": ("Clarification required", "Read the message below, then edit your question."),
    "validation_failed": ("Validation failed", "The generated SQL was withheld."),
    "rejected": ("Request rejected", "Read the message below and correct your input."),
    "error": ("Something went wrong", "See the message below."),
}

CSS = """
.gradio-container { max-width: 1180px !important; margin: 0 auto !important; }
.status { padding: 12px 16px; border-left: 6px solid #64748b; background: rgba(100,116,139,.12); }
.status strong { display: block; font-size: 1.1rem; }
.status.validated { border-color: #15803d; background: rgba(21,128,61,.14); }
.status.clarification_required { border-color: #b45309; background: rgba(180,83,9,.16); }
.status.validation_failed, .status.rejected, .status.error {
    border-color: #b91c1c; background: rgba(185,28,28,.14); }
"""


def status_html(status: str) -> str:
    title, hint = STATUS[status]
    return f'<div class="status {status}" role="status"><strong>{title}</strong>{hint}</div>'


def empty_outputs() -> tuple:
    """Order: status, SQL, explanation, tables, conditions, message."""
    return status_html("ready"), "", "", "", "", ""


def format_response(response: QueryResponse) -> tuple:
    return (
        status_html(response.status),
        response.sql_query or "",
        response.explanation or "",
        ", ".join(response.tables_used),
        "\n".join(response.conditions_applied),
        response.reason or "",
    )


def make_handler(factory: Callable[[], TextToSQLPipeline]) -> Callable:
    """Create the pipeline on first use, so the page opens even without a key."""
    pipeline = None
    lock = threading.Lock()

    def generate(question: str, database_schema: str) -> tuple:
        nonlocal pipeline
        try:
            with lock:
                if pipeline is None:
                    pipeline = factory()
            return format_response(pipeline.run(question, database_schema))
        except Exception as error:
            # Never show or log the exception text: it could hold private details.
            logger.error("Request could not be processed: %s", type(error).__name__)
            return format_response(QueryResponse(
                status="error",
                reason="The application could not process the request. "
                       "Check the settings in your .env file, then restart.",
            ))

    return generate


def build_app(factory: Callable[[], TextToSQLPipeline] = TextToSQLPipeline) -> gr.Blocks:
    with gr.Blocks(title="Text-to-SQL Assistant", analytics_enabled=False) as app:
        gr.Markdown(
            "# AI-Powered Text-to-SQL Generator and Query Validation Assistant\n"
            "Ask a question about your database tables and get a checked, "
            "read-only SQLite query. The query is not run against any database."
        )
        with gr.Row():
            with gr.Column(min_width=320):
                schema = gr.Textbox(
                    label="Database schema", lines=7, value=USERS,
                    info="One table per line: table(column TYPE, ...) or CREATE TABLE.",
                )
                question = gr.Textbox(
                    label="Your question", lines=3,
                    placeholder="Show the names of users older than 25",
                )
                with gr.Row():
                    clear = gr.Button("Clear")
                    submit = gr.Button("Generate SQL", variant="primary")
            with gr.Column(min_width=320):
                status = gr.HTML(status_html("ready"))
                message = gr.Textbox(label="Message", lines=3, interactive=False)
                sql = gr.Code(label="SQL query", language="sql-sqlite", lines=5,
                              interactive=False, wrap_lines=True)
                explanation = gr.Textbox(label="Explanation", lines=3, interactive=False)
                tables = gr.Textbox(label="Tables used", interactive=False)
                conditions = gr.Textbox(label="Conditions applied", lines=2, interactive=False)

        gr.Examples(EXAMPLES, inputs=[question, schema], label="Example questions")

        outputs = [status, sql, explanation, tables, conditions, message]
        submit.click(make_handler(factory), [question, schema], outputs,
                     api_visibility="private")
        clear.click(lambda: ("", USERS, *empty_outputs()), None,
                    [question, schema, *outputs], api_visibility="private")
        # An old result must not stay on screen beside edited inputs.
        for box in (question, schema):
            box.input(empty_outputs, None, outputs, api_visibility="private",
                      show_progress="hidden")
    return app


def launch(**options) -> None:
    """Serve on this computer only; no public share link."""
    theme = gr.themes.Base(primary_hue="teal", neutral_hue="slate")
    build_app().launch(theme=theme, css=CSS, share=False,
                       footer_links=[], **options)
