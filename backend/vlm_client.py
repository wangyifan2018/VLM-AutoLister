"""OpenAI-compatible HTTP client for local vLLM / Ollama / Qwen gateways."""

from __future__ import annotations

import logging
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class OpenAICompatibleClient:
    """Minimal /v1/chat/completions client (streaming not supported)."""

    def __init__(
        self,
        base_url: str,
        api_key: str | None,
        timeout: float,
        *,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout
        self._http_client = http_client

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self._api_key:
            h["Authorization"] = f"Bearer {self._api_key}"
        return h

    async def _post_completion(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        response_format: dict[str, str] | None,
    ) -> str:
        url = f"{self._base}/chat/completions"
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": 0.4,
        }
        if response_format:
            payload["response_format"] = response_format

        if self._http_client is not None:
            resp = await self._http_client.post(url, headers=self._headers(), json=payload)
            resp.raise_for_status()
            data = resp.json()
        else:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(url, headers=self._headers(), json=payload)
                resp.raise_for_status()
                data = resp.json()

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("No choices in chat completion response")
        message = choices[0].get("message") or {}
        content = message.get("content")
        if not isinstance(content, str):
            raise RuntimeError("Unexpected message content shape")
        return content

    async def chat_completions(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        response_format: dict[str, str] | None = None,
    ) -> str:
        """
        Call chat completions. If response_format is set and the server returns HTTP 400
        (many local stacks do not support OpenAI json mode), retry once without it.
        """
        if not response_format:
            return await self._post_completion(
                model=model, messages=messages, response_format=None
            )
        try:
            return await self._post_completion(
                model=model, messages=messages, response_format=response_format
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 400:
                logger.info(
                    "chat_completions: dropping response_format after HTTP 400 from %s",
                    self._base,
                )
                return await self._post_completion(
                    model=model, messages=messages, response_format=None
                )
            raise
