import logging
from time import perf_counter

from starlette.applications import Starlette
from starlette.types import ASGIApp, Message, Receive, Scope, Send


_logger = logging.getLogger("uvicorn.error")


class HttpRequestLoggingMiddleware:
    def __init__(self, app: ASGIApp, service_name: str) -> None:
        self.app = app
        self.service_name = service_name

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started_at = perf_counter()
        status_code = 500
        logged = False

        def log_request() -> None:
            nonlocal logged
            if logged:
                return

            logged = True
            route = scope.get("route")
            route_path = getattr(route, "path", "<unmatched>")
            duration_ms = (perf_counter() - started_at) * 1000
            _logger.info(
                "http_request service=%s method=%s route=%s "
                "status_code=%d duration_ms=%.2f",
                self.service_name,
                scope.get("method", ""),
                route_path,
                status_code,
                duration_ms,
            )

        async def send_with_logging(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]

            await send(message)

            if (
                message["type"] == "http.response.body"
                and not message.get("more_body", False)
            ):
                log_request()

        try:
            await self.app(scope, receive, send_with_logging)
        finally:
            log_request()


def install_http_request_logging(app: Starlette, service_name: str) -> None:
    app.add_middleware(
        HttpRequestLoggingMiddleware,
        service_name=service_name,
    )
