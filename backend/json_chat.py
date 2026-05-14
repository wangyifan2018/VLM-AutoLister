"""Retry JSON chat completions until Pydantic validation succeeds."""

from __future__ import annotations

import copy
import logging
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from pydantic import BaseModel

from json_utils import extract_json_object

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

FOLLOWUP = (
    "Your previous reply was not valid JSON or did not match the schema. "
    "Reply with ONLY one JSON object and no markdown code fences."
)


async def parse_chat_json(
    *,
    fetch_content: Callable[[list[dict[str, Any]]], Awaitable[str]],
    messages: list[dict[str, Any]],
    model_cls: type[T],
    retries: int,
) -> T:
    """Call fetch_content(messages) until model_cls validates or retries exhausted."""
    msgs: list[dict[str, Any]] = copy.deepcopy(messages)
    last_err: Exception | None = None
    attempts = max(0, retries) + 1
    for attempt in range(attempts):
        try:
            text = await fetch_content(msgs)
            obj = extract_json_object(text)
            return model_cls.model_validate(obj)
        except Exception as err:
            last_err = err
            logger.warning(
                "parse_chat_json attempt=%s/%s model=%s err=%s",
                attempt + 1,
                attempts,
                model_cls.__name__,
                err,
            )
            msgs = msgs + [{"role": "user", "content": FOLLOWUP}]
    assert last_err is not None
    raise last_err
