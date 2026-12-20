from __future__ import annotations

import asyncio

from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from app.request_limits import RequestBodyLimitMiddleware


def _run_asgi_request(body_messages, headers=(), limit=10, path="/upload"):
    reads = 0

    async def downstream(scope, receive, send):
        body = bytearray()
        try:
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    break
                body.extend(message.get("body", b""))
                if not message.get("more_body", False):
                    break
            response = JSONResponse({"received": len(body)}, status_code=200)
        except HTTPException as exc:
            response = JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        await response(scope, receive, send)

    messages = iter(body_messages)
    async def receive():
        nonlocal reads
        reads += 1
        return next(messages, {"type": "http.disconnect"})

    sent = []
    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "root_path": "",
        "headers": list(headers),
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    middleware = RequestBodyLimitMiddleware(downstream, path_limits={r"/upload": limit})
    asyncio.run(middleware(scope, receive, send))
    status = next(item["status"] for item in sent if item["type"] == "http.response.start")
    response_body = b"".join(
        item.get("body", b"") for item in sent if item["type"] == "http.response.body"
    )
    return status, response_body, reads


def test_rejects_oversized_content_length_before_reading_body():
    status, body, reads = _run_asgi_request(
        [{"type": "http.request", "body": b"x" * 11, "more_body": False}],
        headers=[(b"content-length", b"11")],
    )
    assert status == 413
    assert b"maximum size" in body
    assert reads == 0


def test_rejects_chunked_body_when_streamed_bytes_exceed_limit():
    status, body, _ = _run_asgi_request([
        {"type": "http.request", "body": b"x" * 6, "more_body": True},
        {"type": "http.request", "body": b"y" * 5, "more_body": True},
        {"type": "http.request", "body": b"", "more_body": False},
    ])
    assert status == 413
    assert b"maximum size" in body


def test_accepts_body_at_exact_limit():
    status, body, _ = _run_asgi_request([
        {"type": "http.request", "body": b"x" * 10, "more_body": False},
    ])
    assert status == 200
    assert b'"received":10' in body



def test_limit_is_scoped_to_configured_upload_routes():
    status, body, _ = _run_asgi_request(
        [{"type": "http.request", "body": b"x" * 11, "more_body": False}],
        headers=[(b"content-length", b"11")],
        path="/api/pets/42/attachments",
    )
    assert status == 200

    status, body, reads = _run_asgi_request(
        [{"type": "http.request", "body": b"x" * 11, "more_body": False}],
        headers=[(b"content-length", b"11")],
        path="/upload",
    )
    assert status == 413
    assert reads == 0


def test_profile_photo_route_uses_its_own_smaller_limit():
    middleware = RequestBodyLimitMiddleware(
        lambda scope, receive, send: None,
        path_limits={
            r"/api/pets/\\d+/attachments": 26,
            r"/api/(?:owners|pets|users)/\\d+/photo": 6,
        },
    )
    scope = {"method": "POST", "path": "/api/pets/7/photo"}
    assert middleware._limit_for(scope) == 6
    assert middleware._limit_for({"method": "POST", "path": "/api/pets/7/attachments"}) == 26
    assert middleware._limit_for({"method": "GET", "path": "/api/pets/7/attachments"}) is None
