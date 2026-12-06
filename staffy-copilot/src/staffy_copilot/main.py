"""FastAPI application entry point: `uvicorn staffy_copilot.main:app`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from staffy_copilot.api import router
from staffy_copilot.chat_api import router as chat_router
from staffy_copilot.config import get_settings
from staffy_copilot.db import get_engine
from staffy_copilot.llm import OpenAICompatibleLLM
from staffy_copilot.rate_limit import RateLimiter
from staffy_copilot.staffy_client import StaffyApiError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    # One shared HTTP connection pool to the Spring backend.
    app.state.staffy_http = httpx.AsyncClient(
        base_url=settings.staffy_api_url, timeout=settings.staffy_api_timeout_seconds
    )
    app.state.llm = OpenAICompatibleLLM(settings)
    app.state.rate_limiter = RateLimiter(settings.chat_rate_limit_per_hour, window_seconds=3600)
    app.state.daily_limiter = RateLimiter(settings.chat_daily_limit, window_seconds=86400)
    try:
        yield
    finally:
        await app.state.staffy_http.aclose()
        await get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Staffy Copilot", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(StaffyApiError)
    async def staffy_api_error(_: Request, exc: StaffyApiError) -> JSONResponse:
        # Pass Spring's client errors (401/403/404/400) through; report its failures as 502.
        code = exc.status_code if exc.status_code < 500 or exc.status_code == 503 else 502
        return JSONResponse(status_code=code, content={"detail": exc.message})

    app.include_router(router)
    app.include_router(chat_router)
    return app


app = create_app()
