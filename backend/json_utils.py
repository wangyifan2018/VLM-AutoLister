"""Parse JSON objects from LLM text (handles ```json fences)."""

from __future__ import annotations

import json
import re
from typing import Any


def extract_json_object(text: str) -> dict[str, Any]:
    """Return the first JSON object found in model output."""
    raw = text.strip()
    if not raw:
        raise ValueError("Empty model output")

    fence = re.match(r"^```(?:json)?\s*\n?", raw, re.IGNORECASE)
    if fence:
        raw = raw[fence.end() :]
        raw = re.sub(r"\n```\s*$", "", raw, flags=re.IGNORECASE).strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No JSON object found in model output") from None
        try:
            return json.loads(raw[start : end + 1])
        except json.JSONDecodeError as err:
            raise ValueError("Model output is not valid JSON") from err
