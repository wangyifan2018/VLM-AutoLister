import pytest

from config import Settings
from pipeline import ImagePayloadTooLarge, InvalidImagePayload, _is_xhs, generate_listing
from pipeline import decode_image_payload
from schemas import ListingRequest


@pytest.mark.asyncio
async def test_mock_listing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VLM_BASE_URL", raising=False)
    monkeypatch.setenv("MOCK_DELAY_SECONDS", "0")
    settings = Settings.load()
    body = ListingRequest(
        image_base64="Zm9v",
        platform="amazon",
        language="en",
        tone="professional",
    )
    out = await generate_listing(settings, body)
    assert len(out.bullet_points) == 5
    assert out.title


@pytest.mark.asyncio
async def test_payload_too_large(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VLM_BASE_URL", raising=False)
    monkeypatch.setenv("MOCK_DELAY_SECONDS", "0")
    monkeypatch.setenv("MAX_BASE64_INPUT_CHARS", "10")
    settings = Settings.load()
    body = ListingRequest(
        image_base64="x" * 50,
        platform="amazon",
        language="en",
        tone="professional",
    )
    with pytest.raises(ImagePayloadTooLarge):
        await generate_listing(settings, body)


def test_decode_image_payload_raises_on_bad_base64() -> None:
    """Malformed base64 should raise InvalidImagePayload (not a 500)."""
    settings = Settings.load()
    body = ListingRequest(
        image_base64="not!valid@base64###",
        platform="amazon",
        language="en",
        tone="professional",
    )
    with pytest.raises(InvalidImagePayload):
        decode_image_payload(settings, body)


def test_decode_image_payload_accepts_data_url_prefix() -> None:
    """data: URI prefix should be stripped before decoding."""
    import base64
    raw = base64.b64encode(b"\xff\xd8\xff" + b"\x00" * 10).decode()
    data_url = f"data:image/jpeg;base64,{raw}"
    settings = Settings.load()
    body = ListingRequest(
        image_base64=data_url,
        platform="amazon",
        language="en",
        tone="professional",
    )
    image_bytes, mime_url = decode_image_payload(settings, body)
    assert image_bytes[:3] == b"\xff\xd8\xff"
    assert mime_url.startswith("data:image/jpeg;base64,")


# ---------------------------------------------------------------------------
# _is_xhs helper
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("platform", ["xiaohongshu", "xhs", "redbook", "XHS", "Xiaohongshu"])
def test_is_xhs_true(platform: str) -> None:
    assert _is_xhs(platform) is True


@pytest.mark.parametrize("platform", ["amazon", "shopify", "tiktok", ""])
def test_is_xhs_false(platform: str) -> None:
    assert _is_xhs(platform) is False


@pytest.mark.asyncio
async def test_mock_listing_xhs_respects_constraints(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mock path applies channel constraints even for xiaohongshu."""
    monkeypatch.delenv("VLM_BASE_URL", raising=False)
    monkeypatch.setenv("MOCK_DELAY_SECONDS", "0")
    settings = Settings.load()
    body = ListingRequest(
        image_base64="Zm9v",
        platform="xiaohongshu",
        language="zh",
        tone="grass",
    )
    out = await generate_listing(settings, body)
    # XHS max_title_len = 50; mock title may be longer in source but must be truncated
    assert len(out.title) <= 50
    assert len(out.bullet_points) <= 5
