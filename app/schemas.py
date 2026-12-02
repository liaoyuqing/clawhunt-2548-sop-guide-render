"""Pydantic response models."""
from __future__ import annotations

from pydantic import BaseModel


class GuideBlock(BaseModel):
    title: str
    body_html: str


class RenderedAsset(BaseModel):
    asset_id: str
    asset_type: str
    title: str
    body_html: str
    missing_vars: list[str]


class GuideResponse(BaseModel):
    task_id: str
    org_id: str
    current_step: str
    template_id: str
    template_version: str
    guide: GuideBlock
    assets: list[RenderedAsset]
    missing_vars: list[str]


class UsageStatItem(BaseModel):
    template_id: str
    template_version: str
    step: str
    asset_id: str
    asset_type: str
    use_count: int


class UsageResponse(BaseModel):
    items: list[UsageStatItem]

