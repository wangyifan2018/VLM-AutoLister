from pydantic import BaseModel, Field


class ProductFacts(BaseModel):
    """Structured visual understanding from step A (VLM)."""

    product_name: str | None = None
    category: str | None = None
    materials: list[str] = Field(default_factory=list)
    colors: list[str] = Field(default_factory=list)
    key_features: list[str] = Field(default_factory=list)
    concerns_notes: str | None = None
    target_use_cases: list[str] = Field(default_factory=list)


class ListingRequest(BaseModel):
    """Request payload for listing generation (image as base64 string)."""

    image_base64: str = Field(
        ...,
        description="Base64-encoded image bytes (raw or data-URL payload without prefix is accepted).",
    )
    platform: str = Field(..., description="Target marketplace, e.g. amazon, shopify.")
    language: str = Field(..., description="Target language code or name, e.g. de, German.")
    tone: str = Field(..., description="Desired tone, e.g. professional, seo.")


class ListingResponse(BaseModel):
    """Structured listing copy returned to the client."""

    title: str
    bullet_points: list[str]
    description: str
    keywords: list[str]
