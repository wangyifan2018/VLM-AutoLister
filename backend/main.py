import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.base import BaseHTTPMiddleware

from channel_packs import constraints_public_dict
from config import Settings
from pipeline import (
    ImagePayloadTooLarge,
    InvalidImagePayload,
    generate_listing as run_pipeline,
    stream_listing_ndjson,
)
from rate_limit import SlidingWindowLimiter
from schemas import ListingRequest, ListingResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_boot = Settings.load()
_rate_limiter = SlidingWindowLimiter(_boot.rate_limit_per_minute)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Reload settings fresh so test monkeypatches (and hot-env-reload) take effect.
    settings = Settings.load()
    app.state.settings = settings
    app.state.http_client = httpx.AsyncClient(timeout=settings.http_timeout_seconds)
    logger.info("Shared httpx.AsyncClient created (timeout=%ss)", settings.http_timeout_seconds)
    yield
    await app.state.http_client.aclose()
    logger.info("Shared httpx.AsyncClient closed")


class SecurityGateMiddleware(BaseHTTPMiddleware):
    """API key (optional) + per-IP rate limit for /api/* (except OPTIONS)."""

    def __init__(self, app, api_keys: frozenset[str], limiter: SlidingWindowLimiter):
        super().__init__(app)
        self._api_keys = api_keys
        self._limiter = limiter

    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path
        if path.startswith("/api/"):
            client = request.client.host if request.client else "unknown"
            if not self._limiter.allow(client):
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests; slow down."},
                )

            # Prefer api_keys from app.state (set by lifespan, respects env overrides)
            # so that test fixtures can monkeypatch API_KEYS before startup.
            state_settings = getattr(request.app.state, "settings", None)
            api_keys = state_settings.api_keys if state_settings is not None else self._api_keys

            if api_keys and not path.startswith("/api/v1/channel-constraints"):
                token = request.headers.get("x-api-key") or request.headers.get(
                    "authorization", ""
                ).removeprefix("Bearer ").strip()
                if token not in api_keys:
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Invalid or missing API key."},
                    )

        return await call_next(request)


_cors_origins = list(_boot.cors_origins)
_cors_allow_credentials = "*" not in _boot.cors_origins

app = FastAPI(
    title="VLM-AutoLister API",
    description="Backend for cross-border listing generation (mock, single-shot VLM, or two-hop VLM+LLM).",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    SecurityGateMiddleware,
    api_keys=_boot.api_keys,
    limiter=_rate_limiter,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ImagePayloadTooLarge)
async def image_too_large_handler(
    _request: Request, exc: ImagePayloadTooLarge
) -> JSONResponse:
    return JSONResponse(status_code=413, content={"detail": str(exc)})


@app.exception_handler(InvalidImagePayload)
async def invalid_image_handler(
    _request: Request, exc: InvalidImagePayload
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/channel-constraints/{platform}")
async def channel_constraints(platform: str) -> dict[str, int | None]:
    return constraints_public_dict(platform)


@app.post("/api/v1/generate-listing", response_model=ListingResponse)
async def generate_listing(request: Request, body: ListingRequest) -> ListingResponse:
    """
    Generate listing copy. Modes (see README):
    - No VLM_BASE_URL: deterministic mock after MOCK_DELAY_SECONDS.
    - VLM_BASE_URL set, TWO_HOP false/unset: single multimodal call returning JSON listing.
    - TWO_HOP=true + LLM_MODEL: vision facts (VLM) then text rewrite (LLM).
    """
    settings: Settings = request.app.state.settings
    http_client: httpx.AsyncClient = request.app.state.http_client
    logger.info(
        "generate_listing platform=%s language=%s tone=%s image_b64_len=%s vlm=%s two_hop=%s",
        body.platform,
        body.language,
        body.tone,
        len(body.image_base64),
        bool(settings.vlm_base_url),
        settings.two_hop_enabled(),
    )
    return await run_pipeline(settings, body, http_client=http_client)


@app.post("/api/v1/generate-listing-stream")
async def generate_listing_stream(request: Request, body: ListingRequest) -> StreamingResponse:
    """NDJSON stream: `progress` lines then one `result` or `error` object."""
    settings: Settings = request.app.state.settings
    http_client: httpx.AsyncClient = request.app.state.http_client
    logger.info(
        "generate_listing_stream platform=%s language=%s tone=%s",
        body.platform,
        body.language,
        body.tone,
    )

    return StreamingResponse(
        stream_listing_ndjson(settings, body, http_client=http_client),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
