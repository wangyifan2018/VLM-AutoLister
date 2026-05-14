"""Marketplace-specific limits, prompt hints, and light compliance sanitization."""

from __future__ import annotations

import re
from dataclasses import dataclass

from schemas import ListingResponse


@dataclass(frozen=True)
class ChannelConstraints:
    max_title_len: int
    max_bullets: int
    max_description_chars: int | None
    max_keyword_phrases: int | None


def constraints_for_platform(platform: str) -> ChannelConstraints:
    p = platform.strip().lower()
    if p == "amazon":
        return ChannelConstraints(
            max_title_len=200,
            max_bullets=5,
            max_description_chars=4000,
            max_keyword_phrases=25,
        )
    if p == "shopify":
        return ChannelConstraints(
            max_title_len=255,
            max_bullets=6,
            max_description_chars=None,
            max_keyword_phrases=30,
        )
    if p in ("tiktok", "tiktok_shop", "tiktok-shop"):
        return ChannelConstraints(
            max_title_len=300,
            max_bullets=5,
            max_description_chars=2000,
            max_keyword_phrases=20,
        )
    if p in ("xiaohongshu", "xhs", "redbook"):
        return ChannelConstraints(
            max_title_len=50,
            max_bullets=5,
            max_description_chars=1000,
            max_keyword_phrases=10,
        )
    return ChannelConstraints(
        max_title_len=220,
        max_bullets=5,
        max_description_chars=None,
        max_keyword_phrases=25,
    )


def channel_system_hint(platform: str) -> str:
    p = platform.strip().lower()
    if p == "amazon":
        return (
            "Amazon: title must be factual and keyword-rich; exactly five bullet points "
            "starting with a short capitalized hook; avoid prohibited medical/absolute claims. "
            + amazon_listing_rubric()
        )
    if p == "shopify":
        return (
            "Shopify PDP: brand-forward tone; longer description allowed; bullets can be "
            "benefit-led with light emoji only if tone is catchy. "
            "Avoid unverifiable sustainability superlatives unless visible on-pack."
        )
    if p in ("tiktok", "tiktok_shop", "tiktok-shop"):
        return (
            "TikTok Shop: punchy, short lines; social proof style; avoid exaggerated claims; "
            "optimize for mobile skimming. No clickbait that contradicts the image."
        )
    if p in ("xiaohongshu", "xhs", "redbook"):
        return (
            "小红书笔记：标题必须含 emoji 和悬念词或数字，前 10 字决定是否被点击；"
            "正文三段式：① 痛点共情（1-2句，让读者感到\u201c说的就是我\u201d）"
            "② 产品解析（主体，每小节 emoji 开头，口语化闺蜜式语气）"
            "③ 效果收尾+互动引导（引导点赞/收藏/评论）；"
            "语言自然有网感，避免硬广感；"
            "话题标签组合：品类核心词+使用场景词+泛流量词。"
        )
    return "General e-commerce listing; clear benefits; honest specs."


def amazon_listing_rubric() -> str:
    return (
        "Rubric: (1) No disease/medical claims. (2) No 'FDA approved' unless printed on product. "
        "(3) Avoid '100% guaranteed' / '#1 best' unless packaging shows rank. "
        "(4) Bullets lead with tangible benefit + spec. (5) Title under 200 chars, no ALL CAPS spam."
    )


def _forbidden_patterns(platform: str) -> list[tuple[str, str]]:
    """(regex, replacement) pairs applied case-insensitively."""
    p = platform.strip().lower()
    common: list[tuple[str, str]] = [
        (r"\b\d{1,3}%\s*(cure|cures)\b", "supports wellness goals"),
        (r"\bFDA\s+approved\b", "meets applicable regional product rules (verify locally)"),
        (r"\b100%\s*guaranteed\b", "designed for reliable everyday use"),
        (r"\b#1\s+best\s+seller\b", "popular choice among shoppers"),
    ]
    if p == "amazon":
        return common + [
            (r"\btreats\s+cancer\b", "[removed unverifiable claim]"),
            (r"\bcures\s+covid\b", "[removed unverifiable claim]"),
        ]
    if p in ("tiktok", "tiktok_shop", "tiktok-shop"):
        return common + [
            (r"\bviral\s+sensation\b", "trending style"),
        ]
    if p in ("xiaohongshu", "xhs", "redbook"):
        # Chinese advertising law sensitive terms
        xhs_patterns: list[tuple[str, str]] = [
            (r"最好(?:的)?", "很不错的"),
            (r"第一(?:名|款|品牌)?", "备受好评的"),
            (r"最优(?:秀|质)?", "优质的"),
            (r"无副作用", "温和配方（请关注个人体质）"),
            (r"根治", "有效改善"),
            (r"100%\s*有效", "体验效果因人而异"),
            (r"绝对(?:安全|有效|无害)", "相对温和"),
            (r"极致(?:效果|功效)", "显著效果"),
            (r"无(?:任何)?刺激", "温和低刺激（敏感肌建议先测试）"),
        ]
        return common + xhs_patterns
    return common


def sanitize_listing_copy(listing: ListingResponse, platform: str) -> tuple[ListingResponse, list[str]]:
    """Soft-remove risky phrases; returns warnings for any substitution."""
    warnings: list[str] = []
    patterns = _forbidden_patterns(platform)

    def scrub(text: str) -> str:
        out = text
        for pat, repl in patterns:
            new, n = re.subn(pat, repl, out, flags=re.IGNORECASE)
            if n:
                warnings.append(f"Sanitized pattern `{pat}` ({n}x)")
            out = new
        return out

    title = scrub(listing.title)
    desc = scrub(listing.description)
    bullets = [scrub(b) for b in listing.bullet_points]
    kws = [scrub(k) for k in listing.keywords]
    return (
        ListingResponse(
            title=title,
            bullet_points=bullets,
            description=desc,
            keywords=kws,
        ),
        warnings,
    )


def apply_channel_constraints(
    listing: ListingResponse, platform: str
) -> ListingResponse:
    c = constraints_for_platform(platform)
    title = listing.title[: c.max_title_len] if listing.title else ""
    bullets = listing.bullet_points[: c.max_bullets]
    desc = listing.description
    if c.max_description_chars is not None and len(desc) > c.max_description_chars:
        desc = desc[: c.max_description_chars].rstrip() + "…"
    kws = listing.keywords
    if c.max_keyword_phrases is not None and len(kws) > c.max_keyword_phrases:
        kws = kws[: c.max_keyword_phrases]
    return ListingResponse(
        title=title,
        bullet_points=bullets,
        description=desc,
        keywords=kws,
    )


def constraints_public_dict(platform: str) -> dict[str, int | None]:
    c = constraints_for_platform(platform)
    return {
        "max_title_len": c.max_title_len,
        "max_bullets": c.max_bullets,
        "max_description_chars": c.max_description_chars,
        "max_keyword_phrases": c.max_keyword_phrases,
    }
