"""Development server: ``uv run python -m bocbang_server``. The web dev server talks to it."""

import logging
import os
from pathlib import Path

import uvicorn

from bocbang_server.app import create_app
from bocbang_server.services import build_services

PORT = 8756

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    data_dir = Path(os.environ.get("BOCBANG_DATA_DIR", "data"))
    uvicorn.run(create_app(build_services(data_dir)), host="127.0.0.1", port=PORT)
