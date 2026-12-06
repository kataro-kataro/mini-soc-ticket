"""앱 팩토리.

실행: uvicorn --factory app.main:create_app
팩토리 방식이라 테스트에서 설정·저장소·검증기를 바꿔 끼울 수 있다.
"""

from __future__ import annotations

import logging
import sys

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .auth import StaticTokenVerifier, TokenVerifier
from .config import Settings, get_settings
from .evidence import EvidenceStorage, InMemoryEvidenceStorage
from .routers import admin, tickets, webhook
from .store import InMemoryTicketStore, TicketStore

logger = logging.getLogger("mini_soc_ticket")

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


def _configure_logging() -> None:
    """앱 로그를 stdout 으로 JSON 한 줄씩 내보낸다. Cloud Run 이 jsonPayload 로 파싱한다."""
    app_logger = logging.getLogger("mini_soc_ticket")
    if not app_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        app_logger.addHandler(handler)
        app_logger.setLevel(logging.INFO)


def create_app(
    settings: Settings | None = None,
    verifier: TokenVerifier | None = None,
    store: TicketStore | None = None,
    evidence: EvidenceStorage | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    _configure_logging()
    # 운영 환경에서는 API 문서 엔드포인트를 끈다 (공격 표면 축소).
    app = FastAPI(title="Mini SOC Ticket API", docs_url=None, redoc_url=None, openapi_url=None)

    app.state.settings = settings
    app.state.verifier = verifier or StaticTokenVerifier(
        settings.lab_tokens_json.get_secret_value()
    )
    app.state.store = store or InMemoryTicketStore()
    app.state.evidence = evidence or InMemoryEvidenceStorage()

    app.include_router(tickets.router)
    app.include_router(webhook.router)
    app.include_router(admin.router)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        for key, value in _SECURITY_HEADERS.items():
            response.headers.setdefault(key, value)
        return response

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        # T-08: 상세 원인은 서버 로그에만 남기고, 응답에는 일반 메시지만 준다.
        logger.exception("unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(status_code=500, content={"detail": "internal error"})

    @app.get("/healthz", include_in_schema=False)
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    return app
