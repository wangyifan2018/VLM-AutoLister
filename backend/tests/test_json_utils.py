import json

import pytest

from json_utils import extract_json_object


def test_extract_plain_json() -> None:
    obj = {"a": 1}
    assert extract_json_object(json.dumps(obj)) == obj


def test_extract_fenced_json() -> None:
    raw = '```json\n{"title": "x", "n": 1}\n```'
    out = extract_json_object(raw)
    assert out["title"] == "x"


def test_extract_embedded_json() -> None:
    raw = 'Here you go:\n{"k": true}\nThanks.'
    assert extract_json_object(raw) == {"k": True}


def test_empty_raises() -> None:
    with pytest.raises(ValueError):
        extract_json_object("   ")
