"""Listing generation: mock, single-shot VLM, or two-hop VLM + LLM."""

from __future__ import annotations

import asyncio
import base64
import binascii
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any, AsyncIterator

import httpx

from channel_packs import (
    apply_channel_constraints,
    channel_system_hint,
    sanitize_listing_copy,
)
from config import Settings
from json_chat import parse_chat_json
from mock_listing import build_mock_listing
from prompts import (
    listing_rewrite_prompt,
    single_shot_listing_prompt,
    vision_facts_prompt,
    xhs_rewrite_prompt,
    xhs_single_shot_prompt,
)
from schemas import ListingRequest, ListingResponse, ProductFacts
from vlm_client import OpenAICompatibleClient

logger = logging.getLogger(__name__)


def _is_xhs(platform: str) -> bool:
    return platform.strip().lower() in ("xiaohongshu", "xhs", "redbook")


class ImagePayloadTooLarge(ValueError):
    """Raised when base64 payload or decoded image exceeds configured limits."""


class InvalidImagePayload(ValueError):
    """Raised when the base64 payload cannot be decoded (malformed input)."""


def _decode_b64_to_bytes(raw_b64: str) -> bytes:
    s = raw_b64.strip()
    if s.startswith("data:") and "," in s:
        s = s.split(",", 1)[1]
    pad = (-len(s)) % 4
    return base64.b64decode(s + "=" * pad, validate=True)


def _guess_mime(data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def _image_data_url(image_bytes: bytes) -> str:
    mime = _guess_mime(image_bytes)
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime};base64,{b64}"


def validate_image_payload(settings: Settings, body: ListingRequest) -> None:
    if len(body.image_base64) > settings.max_base64_input_chars:
        raise ImagePayloadTooLarge(
            f"image_base64 exceeds max_base64_input_chars={settings.max_base64_input_chars}"
        )
    # Validate base64 format early so malformed payloads are rejected in all modes,
    # including mock mode where decode_image_payload would otherwise not be reached.
    try:
        _decode_b64_to_bytes(body.image_base64)
    except (binascii.Error, ValueError) as exc:
        raise InvalidImagePayload(f"Malformed base64 image payload: {exc}") from exc


def decode_image_payload(settings: Settings, body: ListingRequest) -> tuple[bytes, str]:
    try:
        image_bytes = _decode_b64_to_bytes(body.image_base64)
    except (binascii.Error, ValueError) as exc:
        raise InvalidImagePayload(f"Malformed base64 image payload: {exc}") from exc
    if len(image_bytes) > settings.max_image_bytes:
        raise ImagePayloadTooLarge(
            f"Decoded image exceeds max_image_bytes={settings.max_image_bytes}"
        )
    return image_bytes, _image_data_url(image_bytes)


async def _tap(
    on_step: Callable[[str], Awaitable[None]] | None, name: str
) -> None:
    if on_step:
        await on_step(name)


async def _generate_inner(
    settings: Settings,
    body: ListingRequest,
    *,
    on_step: Callable[[str], Awaitable[None]] | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> ListingResponse:
    validate_image_payload(settings, body)
    if not settings.vlm_base_url:
        await _tap(on_step, "mock_wait")
        await asyncio.sleep(settings.mock_delay_seconds)
        await _tap(on_step, "mock_listing")
        raw = build_mock_listing(body)
        cleaned, warns = sanitize_listing_copy(raw, body.platform)
        for w in warns:
            logger.info("sanitize: %s", w)
        return apply_channel_constraints(cleaned, body.platform)

    _image_bytes, data_url = decode_image_payload(settings, body)
    await _tap(on_step, "image_ready")

    vlm_client = OpenAICompatibleClient(
        settings.vlm_base_url,
        settings.vlm_api_key,
        settings.http_timeout_seconds,
        http_client=http_client,
    )
    rf = (
        {"type": "json_object"}
        if settings.use_json_response_format
        else None
    )

    if settings.two_hop_enabled():
        await _tap(on_step, "vlm_facts")

        async def fetch_facts(msgs: list[dict[str, Any]]) -> str:
            return await vlm_client.chat_completions(
                model=settings.vlm_model,
                messages=msgs,
                response_format=rf,
            )

        facts_messages: list[dict[str, Any]] = [
            {"role": "system", "content": vision_facts_prompt()},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Analyze this product image."},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ]
        facts = await parse_chat_json(
            fetch_content=fetch_facts,
            messages=facts_messages,
            model_cls=ProductFacts,
            retries=settings.json_parse_retries,
        )

        llm_base = settings.effective_llm_base_url()
        if not llm_base or not settings.llm_model:
            raise RuntimeError(
                "TWO_HOP is enabled but LLM_BASE_URL / LLM_MODEL is not configured"
            )
        llm_client = OpenAICompatibleClient(
            llm_base,
            settings.vlm_api_key,
            settings.http_timeout_seconds,
            http_client=http_client,
        )
        await _tap(on_step, "llm_rewrite")

        if _is_xhs(body.platform):
            system = xhs_rewrite_prompt(tone=body.tone)
        else:
            hint = channel_system_hint(body.platform)
            system = listing_rewrite_prompt(
                platform=body.platform,
                language=body.language,
                tone=body.tone,
                channel_hint=hint,
            )
        user_payload = json.dumps(facts.model_dump(), ensure_ascii=False)

        async def fetch_listing(msgs: list[dict[str, Any]]) -> str:
            return await llm_client.chat_completions(
                model=settings.llm_model,
                messages=msgs,
                response_format=rf,
            )

        listing = await parse_chat_json(
            fetch_content=fetch_listing,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_payload},
            ],
            model_cls=ListingResponse,
            retries=settings.json_parse_retries,
        )
    else:
        if settings.two_hop and not settings.llm_model:
            logger.warning("TWO_HOP set but LLM_MODEL missing; using single-shot VLM path.")
        await _tap(on_step, "vlm_single_shot")

        if _is_xhs(body.platform):
            system = xhs_single_shot_prompt(tone=body.tone)
            user_text = "请观察这张商品图片，生成小红书笔记 JSON。"
        else:
            hint = channel_system_hint(body.platform)
            system = single_shot_listing_prompt(
                platform=body.platform,
                language=body.language,
                tone=body.tone,
                channel_hint=hint,
            )
            user_text = "Generate the listing JSON from this image."

        async def fetch_listing(msgs: list[dict[str, Any]]) -> str:
            return await vlm_client.chat_completions(
                model=settings.vlm_model,
                messages=msgs,
                response_format=rf,
            )

        listing = await parse_chat_json(
            fetch_content=fetch_listing,
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            model_cls=ListingResponse,
            retries=settings.json_parse_retries,
        )

    await _tap(on_step, "sanitize")
    cleaned, warns = sanitize_listing_copy(listing, body.platform)
    for w in warns:
        logger.info("sanitize: %s", w)
    await _tap(on_step, "apply_channel_constraints")
    out = apply_channel_constraints(cleaned, body.platform)
    await _tap(on_step, "done")
    return out


async def generate_listing(
    settings: Settings,
    body: ListingRequest,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> ListingResponse:
    if settings.two_hop_enabled():
        logger.info(
            "pipeline mode=two_hop vlm_model=%s llm_model=%s",
            settings.vlm_model,
            settings.llm_model,
        )
    elif settings.vlm_base_url:
        logger.info("pipeline mode=single_shot model=%s", settings.vlm_model)
    return await _generate_inner(settings, body, on_step=None, http_client=http_client)


async def stream_listing_ndjson(
    settings: Settings,
    body: ListingRequest,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> AsyncIterator[bytes]:
    """NDJSON stream: progress lines then a single result object."""

    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def on_step(name: str) -> None:
        await queue.put({"type": "progress", "step": name})

    async def runner() -> None:
        try:
            listing = await _generate_inner(
                settings, body, on_step=on_step, http_client=http_client
            )
            await queue.put({"type": "result", "listing": listing.model_dump()})
        except Exception as err:
            await queue.put({"type": "error", "message": str(err)})
        finally:
            await queue.put({"type": "_end"})

    task = asyncio.create_task(runner())
    try:
        while True:
            item = await queue.get()
            if item.get("type") == "_end":
                break
            yield (json.dumps(item, ensure_ascii=False) + "\n").encode("utf-8")
    finally:
        if not task.done():
            task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
