"""Response schemas for the guide and usage endpoints."""
from __future__ import annotations

from pydantic import BaseModel, Field


class AssetView(BaseModel):
    """One rendered related asset."""

    asset_id: str
    kind: str
    title: str
    rendered_body: str
    missing_vars: list[str] = Field(default_factory=list)


class GuideView(BaseModel):
    """The guide response body."""

    task_id: str
    step_id: str
    guide_text: str
    assets: list[AssetView] = Field(default_factory=list)
    missing_vars: list[str] = Field(default_factory=list)


class UsageRow(BaseModel):
    template_id: str
    template_version: str
    step_id: str
    asset_id: str
    asset_type: str
    use_count: int


class UsageView(BaseModel):
    items: list[UsageRow] = Field(default_factory=list)

