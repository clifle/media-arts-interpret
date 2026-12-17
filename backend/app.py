"""Entry point for Hugging Face Spaces (and any host that runs `python app.py`).

Spaces installs requirements.txt and runs this file. It serves the FastAPI
platform (which also serves the built frontend) on the port Spaces provides
(7860 by default). The LLM key and a site password are read from Space secrets.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import uvicorn

# Make the built frontend available to the API (which serves app/platform/static).
_HERE = Path(__file__).resolve().parent
_STATIC = _HERE / "app" / "platform" / "static"
_PREBUILT = _HERE.parent / "frontend" / "prebuilt"
if not _STATIC.exists() and _PREBUILT.exists():
    shutil.copytree(_PREBUILT, _STATIC)

# Importing the app triggers the lifespan build (dataset, graph, index, engine).
from app.platform.api import app  # noqa: E402,F401

if __name__ == "__main__":
    port = int(os.getenv("PORT", "7860"))
    uvicorn.run("app.platform.api:app", host="0.0.0.0", port=port)
