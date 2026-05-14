"""Prompt templates for VLM / LLM stages."""

from __future__ import annotations


def vision_facts_prompt() -> str:
    return """You are a product vision analyst. Look at the product image and output ONLY one JSON object (no markdown) with keys:
- product_name: string or null
- category: string or null
- materials: array of strings
- colors: array of strings
- key_features: array of strings (observable facts from the image)
- concerns_notes: string or null (e.g. unclear text, reflections, packaging ambiguity)
- target_use_cases: array of strings
Be factual; do not invent certifications or brand names not visible."""


def listing_rewrite_prompt(
    *,
    platform: str,
    language: str,
    tone: str,
    channel_hint: str,
) -> str:
    return f"""You are an expert cross-border e-commerce copywriter.

Channel hint: {channel_hint}

Target platform (machine code): {platform}
Target language (code or name): {language}
Tone: {tone}

Input: JSON object "facts" describing the product (from a vision model).

Output ONLY one JSON object with keys exactly:
- title: string (SEO-oriented product title in the target language)
- bullet_points: array of strings (exactly five items unless facts clearly insufficient, then as many strong bullets as possible up to five)
- description: string (multi-sentence PDP description in the target language)
- keywords: array of strings (short search phrases, no #, in the target language)

Rules: respect the channel hint; no medical/legal guarantees unless facts explicitly support them; no competitor trademarks unless present in facts."""


def single_shot_listing_prompt(
    *,
    platform: str,
    language: str,
    tone: str,
    channel_hint: str,
) -> str:
    return f"""You are an expert cross-border e-commerce copywriter.

Channel hint: {channel_hint}

Target platform (machine code): {platform}
Target language (code or name): {language}
Tone: {tone}

Look at the attached product image and output ONLY one JSON object (no markdown) with keys exactly:
- title: string
- bullet_points: array of strings (five items when possible)
- description: string
- keywords: array of strings

Be factual about what is visible; do not invent certifications."""


_XHS_TONE_GUIDE = {
    "grass": "种草闺蜜体——像向好朋友安利一样，真诚、生活化、有共鸣感",
    "catchy": "反差感种草——先抛出反直觉观点或痛点，再惊喜揭晓产品，制造情绪波动",
    "professional": "专业测评体——有数据、有对比、有逻辑，像专业博主真实使用后的客观分析",
    "seo": "关键词密集种草——自然植入高搜索量词汇，标题和正文关键词前置，兼顾 SEO 权重",
}


def xhs_single_shot_prompt(*, tone: str) -> str:
    tone_desc = _XHS_TONE_GUIDE.get(tone, f"语气：{tone}")
    return f"""你是一位拥有百万粉丝的小红书种草博主，同时具备消费心理学和市场营销专业背景，深谙小红书平台算法与用户心理。

写作风格：{tone_desc}

仔细观察商品图片，输出唯一一个 JSON 对象（不加 markdown 代码块），字段如下：
- title: 笔记标题（20-30 字，含 1-2 个 emoji，含数字或悬念词；前 10 字必须抓住眼球；示例风格："✨3步搞定哑光唇妆，新手零失败！"）
- bullet_points: 核心卖点数组（3-5 条，每条 emoji 开头，15 字内简短有力，突出最吸引人的卖点）
- description: 笔记正文（500-800 字，严格三段式结构：
    第一段「痛点共情」：1-2 句让读者感到"说的就是我"的场景描写；
    第二段「产品解析」：主体部分，分 2-4 个小节，每小节 emoji 开头作为小标题，口语化介绍产品特点、使用感受和效果；
    第三段「效果收尾」：总结使用体验，引导读者点赞/收藏/评论互动；
    全程语气自然有网感，像真实用户的分享而非广告）
- keywords: 话题标签数组（6-10 个裸词，不含 # 号；搭配规则：2 个品类核心词 + 3 个使用场景词 + 2 个泛流量词，例如：["护肤", "面膜推荐", "睡前护肤", "懒人护肤", "学生党", "好物分享", "种草"]）

禁忌（违反则无效）：
- 不得出现：最好、第一、最优、根治、无副作用、100%有效、极致、绝对安全等广告法敏感词
- 不得捏造图片中不可见的成分、认证、品牌或功效数据
- 所有文字使用简体中文，不夹杂英文（品牌名或成分专有名词除外）"""


def xhs_rewrite_prompt(*, tone: str) -> str:
    """Two-hop stage B: rewrite ProductFacts JSON into a Xiaohongshu note."""
    tone_desc = _XHS_TONE_GUIDE.get(tone, f"语气：{tone}")
    return f"""你是一位拥有百万粉丝的小红书种草博主，同时具备消费心理学和市场营销专业背景。

写作风格：{tone_desc}

输入：一个描述商品信息的 JSON 对象（由视觉模型提取）。

根据输入信息，输出唯一一个 JSON 对象（不加 markdown 代码块），字段如下：
- title: 笔记标题（20-30 字，含 1-2 个 emoji，含数字或悬念词，前 10 字抓眼球）
- bullet_points: 核心卖点数组（3-5 条，每条 emoji 开头，15 字内）
- description: 笔记正文（500-800 字，三段式：痛点共情→产品解析（分节 emoji 小标题）→效果收尾+互动引导；语气口语化、有网感）
- keywords: 话题标签数组（6-10 个裸词，不含 # 号；品类核心词+场景词+泛流量词搭配）

禁忌：不得出现广告法敏感词（最好/第一/最优/根治/无副作用等）；不得捏造未在输入中出现的认证或成分。
所有文字使用简体中文。"""
