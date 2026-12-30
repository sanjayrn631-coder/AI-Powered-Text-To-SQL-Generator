"""Application entry point: starts the Gradio interface."""

from text_to_sql.ui import launch

if __name__ == "__main__":
    launch(inbrowser=True)
