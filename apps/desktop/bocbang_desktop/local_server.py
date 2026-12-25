"""Runs the server on a background thread, on a port only this machine can reach."""

import contextlib
import socket
import threading
import time
from types import TracebackType

import uvicorn
from fastapi import FastAPI

START_SECONDS = 20.0
STOP_SECONDS = 5.0


class LocalServer:
    def __init__(self, app: FastAPI) -> None:
        # Binding first and handing the socket over means no other program can take the port.
        self._socket = socket.create_server(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{self._socket.getsockname()[1]}/"
        # Without a console there is no stderr, which uvicorn's own log set-up needs.
        self._server = uvicorn.Server(uvicorn.Config(app, log_config=None, access_log=False))
        self._thread = threading.Thread(target=self._run, name="server", daemon=True)

    def __enter__(self) -> "LocalServer":
        self._thread.start()
        deadline = time.monotonic() + START_SECONDS
        while not self._server.started:
            if not self._thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("the local server did not start")
            time.sleep(0.01)
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self._server.should_exit = True
        self._thread.join(STOP_SECONDS)

    def _run(self) -> None:
        # uvicorn exits the thread when start-up fails; __enter__ notices and reports it.
        with contextlib.suppress(SystemExit):
            self._server.run(sockets=[self._socket])
