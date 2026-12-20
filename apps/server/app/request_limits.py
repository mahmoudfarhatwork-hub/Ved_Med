from __future__ import annotations

import re

from starlette.responses import JSONResponse


class _RequestBodyTooLarge(Exception):
    pass


class RequestBodyLimitMiddleware:
    """Reject oversized upload bodies before multipart parsing can spool them."""

    def __init__(self, app, path_limits: dict[str, int]) -> None:
        self.app = app
        self.path_limits = tuple(
            (re.compile(pattern), limit)
            for pattern, limit in path_limits.items()
        )
        if any(not isinstance(limit, int) or limit <= 0 for _, limit in self.path_limits):
            raise ValueError("Every request body limit must be a positive integer")

    def _limit_for(self, scope) -> int | None:
        if scope.get("method") != "POST":
            return None
        path = scope.get("path", "")
        for pattern, limit in self.path_limits:
            if pattern.fullmatch(path):
                return limit
        return None

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        max_bytes = self._limit_for(scope)
        if max_bytes is None:
            await self.app(scope, receive, send)
            return

        lengths = [
            value for name, value in scope.get("headers", [])
            if name.lower() == b"content-length"
        ]
        if len(lengths) > 1:
            response = JSONResponse({"detail": "Ambiguous Content-Length header"}, status_code=400)
            await response(scope, receive, send)
            return

        if lengths:
            raw_length = lengths[0].strip()
            if not raw_length or not raw_length.isdigit():
                response = JSONResponse({"detail": "Invalid Content-Length header"}, status_code=400)
                await response(scope, receive, send)
                return
            if int(raw_length) > max_bytes:
                response = JSONResponse(
                    {"detail": "Request body exceeds the configured maximum size"},
                    status_code=413,
                )
                await response(scope, receive, send)
                return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > max_bytes:
                    raise _RequestBodyTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _RequestBodyTooLarge:
            # User middleware runs outside Starlette's ExceptionMiddleware.
            # Convert the internal signal to a response here; raising HTTPException
            # from this layer would escape as a 500 instead of becoming a 413.
            response = JSONResponse(
                {"detail": "Request body exceeds the configured maximum size"},
                status_code=413,
            )
            await response(scope, receive, send)
