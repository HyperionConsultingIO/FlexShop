"""
Refuse browser requests that come from websites the operator has not allowed.

CORS headers only stop another website from reading a response. They do not stop
the request from running, and they do not apply to WebSocket connections. This
guard checks the Origin header before any route runs, for both.

Browsers send no Origin header with some requests, such as opening a page. Those
requests are accepted, like command-line tools: this is not a login.
"""

from collections.abc import Iterable

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class OriginGuardMiddleware:
    """Allow the configured origins and clients that send no Origin header."""

    def __init__(self, app: ASGIApp, allowed_origins: Iterable[str]):
        self.app = app
        self.allowed_origins = frozenset(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            headers = Headers(scope=scope)
            if not self._is_allowed(headers.get("origin")):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                else:
                    response = JSONResponse({"error": "Origin not allowed"}, status_code=403)
                    await response(scope, receive, send)
                return
        await self.app(scope, receive, send)

    def _is_allowed(self, origin: str | None) -> bool:
        return origin is None or "*" in self.allowed_origins or origin in self.allowed_origins
