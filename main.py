"""Application entry point for Render and local hosting."""

import os

from text_to_sql.ui import launch

if __name__ == "__main__":
    launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "7860")),
    )