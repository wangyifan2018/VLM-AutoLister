import pytest

from channel_packs import (
    apply_channel_constraints,
    channel_system_hint,
    constraints_for_platform,
    constraints_public_dict,
    sanitize_listing_copy,
)
from schemas import ListingResponse


# ---------------------------------------------------------------------------
# Amazon
# ---------------------------------------------------------------------------

def test_amazon_constraints_dict() -> None:
    d = constraints_public_dict("amazon")
    assert d["max_title_len"] == 200
    assert d["max_bullets"] == 5


def test_apply_channel_truncates_title() -> None:
    long_title = "x" * 500
    listing = ListingResponse(
        title=long_title,
        bullet_points=["a"],
        description="d",
        keywords=["k"],
    )
    out = apply_channel_constraints(listing, "amazon")
    assert len(out.title) == 200


def test_sanitize_fda_phrase() -> None:
    listing = ListingResponse(
        title="Widget",
        bullet_points=["b"],
        description="This gadget is FDA approved for home use.",
        keywords=["k"],
    )
    cleaned, warns = sanitize_listing_copy(listing, "amazon")
    assert warns
    assert "fda approved" not in cleaned.description.lower()


def test_apply_channel_truncates_bullets_amazon() -> None:
    listing = ListingResponse(
        title="T",
        bullet_points=["b1", "b2", "b3", "b4", "b5", "b6", "b7"],
        description="d",
        keywords=["k"],
    )
    out = apply_channel_constraints(listing, "amazon")
    assert len(out.bullet_points) == 5


def test_apply_channel_truncates_description_with_ellipsis() -> None:
    listing = ListingResponse(
        title="T",
        bullet_points=["b"],
        description="x" * 5000,
        keywords=["k"],
    )
    out = apply_channel_constraints(listing, "amazon")
    assert len(out.description) <= 4001
    assert out.description.endswith("…")


# ---------------------------------------------------------------------------
# TikTok
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("platform", ["tiktok", "tiktok_shop", "tiktok-shop"])
def test_tiktok_constraints(platform: str) -> None:
    c = constraints_for_platform(platform)
    assert c.max_title_len == 300
    assert c.max_bullets == 5
    assert c.max_description_chars == 2000
    assert c.max_keyword_phrases == 20


def test_tiktok_sanitize_viral() -> None:
    listing = ListingResponse(
        title="viral sensation product",
        bullet_points=["b"],
        description="This is a viral sensation among users.",
        keywords=["k"],
    )
    cleaned, warns = sanitize_listing_copy(listing, "tiktok")
    assert warns
    assert "viral sensation" not in cleaned.title.lower()
    assert "viral sensation" not in cleaned.description.lower()


# ---------------------------------------------------------------------------
# Shopify
# ---------------------------------------------------------------------------

def test_shopify_constraints() -> None:
    c = constraints_for_platform("shopify")
    assert c.max_title_len == 255
    assert c.max_description_chars is None  # unlimited


def test_shopify_hint_not_empty() -> None:
    hint = channel_system_hint("shopify")
    assert hint


# ---------------------------------------------------------------------------
# Xiaohongshu
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("platform", ["xiaohongshu", "xhs", "redbook"])
def test_xhs_constraints(platform: str) -> None:
    c = constraints_for_platform(platform)
    assert c.max_title_len == 50
    assert c.max_bullets == 5
    assert c.max_description_chars == 1000
    assert c.max_keyword_phrases == 10


def test_xhs_hint_contains_three_sections() -> None:
    hint = channel_system_hint("xiaohongshu")
    assert "痛点" in hint
    assert "互动" in hint


@pytest.mark.parametrize(
    "sensitive_word",
    ["最好", "第一", "无副作用", "根治", "100%有效"],
)
def test_xhs_sanitize_sensitive_words(sensitive_word: str) -> None:
    listing = ListingResponse(
        title=f"这是{sensitive_word}的产品",
        bullet_points=["b"],
        description=f"使用后{sensitive_word}，推荐购买",
        keywords=["k"],
    )
    cleaned, warns = sanitize_listing_copy(listing, "xiaohongshu")
    assert warns, f"Expected sanitization warning for '{sensitive_word}'"
    assert sensitive_word not in cleaned.title
    assert sensitive_word not in cleaned.description


def test_xhs_apply_constraints_truncates_title() -> None:
    listing = ListingResponse(
        title="好" * 100,
        bullet_points=["b"],
        description="d",
        keywords=["k"],
    )
    out = apply_channel_constraints(listing, "xhs")
    assert len(out.title) == 50
