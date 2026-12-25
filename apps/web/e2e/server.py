"""The real server with a scripted model, for the browser tests.

Usage: server.py SCENARIO, where SCENARIO is ``ready`` or ``no-network``. Prints its address.
"""

import socket
import sys
import tempfile
import time
from pathlib import Path

import uvicorn

from bocbang_core.application.ports import AudioPiece, NoNetwork
from bocbang_core.testing.fakes import ScriptedEngine, ScriptedModelStore
from bocbang_server.app import create_app
from bocbang_server.services import build_services

WEB = Path(__file__).parents[1] / "dist"


class FailsOnce(ScriptedModelStore):
    def install(self, on_progress, on_verify):  # type: ignore[no-untyped-def]
        try:
            super().install(on_progress, on_verify)
        finally:
            self.error = None


def slowly(piece: AudioPiece) -> None:
    time.sleep(0.4)


def main() -> None:
    scenario = sys.argv[1]
    store = ScriptedModelStore()
    if scenario == "no-network":
        store = FailsOnce(present=False, error=NoNetwork(), total_bytes=1_404_711_296)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        app = create_app(build_services(Path(folder), ScriptedEngine(slowly), store), WEB)
        listener = socket.create_server(("127.0.0.1", 0))
        print(f"http://127.0.0.1:{listener.getsockname()[1]}/", flush=True)
        uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(sockets=[listener])


if __name__ == "__main__":
    main()
