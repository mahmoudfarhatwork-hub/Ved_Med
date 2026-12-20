from __future__ import annotations

from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse


class RequestBodyLimitMiddleware:
    """Reject oversized HTTP bodies before multipart parsing can spool them to disk."""

    def __init__(self, app, max_bytes: int) -> None:
        if not isinstance(max_bytes, int) or max_bytes <= 0:
            raise ValueError("max_bytes must be a positive integer")
        self.app = app
        self.max_bytes = max_bytes
        self._detail = "Request body exceeds the configured maximum size"

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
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
            if int(raw_length) > self.max_bytes:
                response = JSONResponse({"detail": self._detail}, status_code=413)
                await response(scope, receive, send)
                return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # FastAPI/Starlette's ExceptionMiddleware converts this into
                    # a 413 response; multipart parsing is aborted at the limit.
                    raise HTTPException(status_code=413, detail=self._detail)
            return message

        await self.app(scope, limited_receive, send)
