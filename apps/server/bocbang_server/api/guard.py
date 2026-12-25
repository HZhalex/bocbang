"""Keeps web pages open in the user's browser away from the app.

Any page can send requests to 127.0.0.1. Two checks stop that without a login:
the Host header must be local, which defeats DNS rebinding, and every request that changes
something needs a custom header, which another site cannot send without a CORS permission
this server never gives.
"""

from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send

HEADER = "x-bocbang"
_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost"})
_READ_ONLY = frozenset({"GET", "HEAD"})


class LocalOnly:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and not _allowed(scope["method"], Headers(scope=scope)):
            await PlainTextResponse("forbidden", status_code=403)(scope, receive, send)
            return
        await self._app(scope, receive, send)


def _allowed(method: str, headers: Headers) -> bool:
    host = headers.get("host", "").rsplit(":", 1)[0]
    return host in _LOCAL_HOSTS and (method in _READ_ONLY or HEADER in headers)
