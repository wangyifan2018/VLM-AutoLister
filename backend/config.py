"""Environment-driven settings for VLM / LLM adapters."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

_logger = logging.getLogger(__name__)


def _truthy(name: str, default: str = "") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


def _parse_csv(name: str) -> list[str]:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


@dataclass(frozen=True)
class Settings:
    """Runtime configuration (no secrets logged)."""

    vlm_base_url: str | None
    vlm_api_key: str | None
    vlm_model: str
    llm_base_url: str | None
    llm_model: str | None
    two_hop: bool
    mock_delay_seconds: float
    http_timeout_seconds: float
    max_image_bytes: int
    max_base64_input_chars: int
    json_parse_retries: int
    use_json_response_format: bool
    cors_origins: tuple[str, ...]
    api_keys: frozenset[str]
    rate_limit_per_minute: int

    @staticmethod
    def load() -> "Settings":
        vlm_base = (os.getenv("VLM_BASE_URL") or "").strip() or None
        llm_base = (os.getenv("LLM_BASE_URL") or "").strip() or None
        llm_model = (os.getenv("LLM_MODEL") or "").strip() or None
        two_hop = _truthy("TWO_HOP")
        origins = _parse_csv("CORS_ORIGINS")
        if not origins:
            _logger.warning(
                "CORS_ORIGINS is not set — defaulting to wildcard '*'. "
                "Set CORS_ORIGINS to explicit origins (e.g. http://localhost:3000) in production."
            )
        cors_tuple = tuple(origins) if origins else ("*",)
        keys_raw = _parse_csv("API_KEYS")
        api_keys = frozenset(keys_raw) if keys_raw else frozenset()
        max_img = int(os.getenv("MAX_IMAGE_BYTES", str(12 * 1024 * 1024)))
        max_b64 = int(os.getenv("MAX_BASE64_INPUT_CHARS", str(20 * 1024 * 1024)))
        return Settings(
            vlm_base_url=vlm_base,
            vlm_api_key=(os.getenv("VLM_API_KEY") or "").strip() or None,
            vlm_model=os.getenv("VLM_MODEL", "qwen2.5-vl-7b-instruct").strip(),
            llm_base_url=llm_base,
            llm_model=llm_model or None,
            two_hop=two_hop,
            mock_delay_seconds=float(os.getenv("MOCK_DELAY_SECONDS", "3")),
            http_timeout_seconds=float(os.getenv("HTTP_TIMEOUT_SECONDS", "120")),
            max_image_bytes=max_img,
            max_base64_input_chars=max_b64,
            json_parse_retries=int(os.getenv("JSON_PARSE_RETRIES", "2")),
            use_json_response_format=_truthy("VLM_JSON_RESPONSE_FORMAT"),
            cors_origins=cors_tuple,
            api_keys=api_keys,
            rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "30")),
        )

    def effective_llm_base_url(self) -> str | None:
        if self.llm_base_url:
            return self.llm_base_url
        return self.vlm_base_url

    def two_hop_enabled(self) -> bool:
        return bool(
            self.two_hop
            and self.vlm_base_url
            and self.llm_model
            and self.effective_llm_base_url()
        )

    def auth_required(self) -> bool:
        return len(self.api_keys) > 0
