"""Bound all mutation request bodies before FastAPI JSON/schema parsing."""

from starlette.responses import JSONResponse


class RequestBodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}:
            return await self.app(scope, receive, send)
        path = scope["path"]
        limit = {
            "/api/snapshots": 1_000_000,
            "/api/knowledge/documents": 1_100_000,
            "/api/webhooks/alerts": 16_000,
        }.get(path, 64_000)

        async def reject(status, message):
            await JSONResponse(
                {"detail": message}, status_code=status, headers={"Cache-Control": "no-store"}
            )(scope, receive, send)

        headers = dict(scope.get("headers", []))
        try:
            length = int(headers.get(b"content-length", b"0"))
            if length < 0:
                raise ValueError()
        except ValueError:
            return await reject(400, "Invalid Content-Length")
        if length > limit:
            return await reject(413, "Request body exceeds this endpoint's byte limit")
        data = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            if len(data) + len(message.get("body", b"")) > limit:
                return await reject(413, "Request body exceeds this endpoint's byte limit")
            data.extend(message.get("body", b""))
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(data), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
