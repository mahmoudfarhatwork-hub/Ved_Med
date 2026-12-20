from __future__ import annotations

import asyncio

from starlette.responses import JSONResponse

from app.request_limits import RequestBodyLimitMiddleware


def _run_asgi_request(body_messages, headers=(), limit=10, path="/upload", path_limits=None):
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
        except Exception as exc:
            if exc.__class__.__name__ == "_RequestBodyTooLarge":
                response = JSONResponse({"detail": "Request body exceeds the configured maximum size"}, status_code=413)
            else:
                raise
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
    middleware = RequestBodyLimitMiddleware(
        downstream,
        path_limits=path_limits if path_limits is not None else {r"/upload": limit},
    )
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


def test_actual_upload_routes_have_separate_body_limits():
    from app.main import (
        MAX_ATTACHMENT_SIZE,
        MAX_PROFILE_IMAGE_SIZE,
        MULTIPART_OVERHEAD_BYTES,
        REQUEST_BODY_LIMITS,
    )

    middleware = RequestBodyLimitMiddleware(
        lambda scope, receive, send: None,
        path_limits=REQUEST_BODY_LIMITS,
    )
    assert middleware._limit_for({"method": "POST", "path": "/api/pets/7/attachments"}) == (
        MAX_ATTACHMENT_SIZE + MULTIPART_OVERHEAD_BYTES
    )
    for path in ("/api/pets/7/photo", "/api/owners/3/photo", "/api/users/2/photo"):
        assert middleware._limit_for({"method": "POST", "path": path}) == (
            MAX_PROFILE_IMAGE_SIZE + MULTIPART_OVERHEAD_BYTES
        )
    assert middleware._limit_for({"method": "GET", "path": "/api/pets/7/attachments"}) is None
    assert middleware._limit_for({"method": "POST", "path": "/api/owners/7"}) is None


def test_actual_attachment_route_rejects_declared_oversize_without_reading_body():
    from app.main import MAX_ATTACHMENT_SIZE, MULTIPART_OVERHEAD_BYTES, REQUEST_BODY_LIMITS

    request_limit = MAX_ATTACHMENT_SIZE + MULTIPART_OVERHEAD_BYTES
    status, body, reads = _run_asgi_request(
        [{"type": "http.request", "body": b"x", "more_body": False}],
        headers=[(b"content-length", str(request_limit + 1).encode("ascii"))],
        path="/api/pets/42/attachments",
        path_limits=REQUEST_BODY_LIMITS,
    )
    assert status == 413
    assert b"maximum size" in body
    assert reads == 0
