"""initial baseline: sop tables + asset usage stats

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-02
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.types import Uuid

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sop_tasks",
        sa.Column("id", Uuid, primary_key=True),
        sa.Column("org_id", sa.String(64), nullable=False),
        sa.Column("site_id", sa.String(64), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("current_step", sa.String(64), nullable=False),
        sa.Column("template_id", sa.String(64), nullable=False),
        sa.Column("template_version", sa.String(32), nullable=False),
        sa.Column("guide_title", sa.String(255), nullable=False),
        sa.Column("guide_body", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sop_tasks_org_id", "sop_tasks", ["org_id"])

    op.create_table(
        "sop_assets",
        sa.Column("id", Uuid, primary_key=True),
        sa.Column("org_id", sa.String(64), nullable=False),
        sa.Column("site_id", sa.String(64), nullable=False),
        sa.Column("task_id", Uuid, sa.ForeignKey("sop_tasks.id"), nullable=False),
        sa.Column("step", sa.String(64), nullable=False),
        sa.Column("asset_type", sa.String(32), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("body", sa.Text, nullable=True),
        sa.Column("kb_doc_id", sa.String(64), nullable=True),
        sa.Column("template_version", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sop_assets_org_id", "sop_assets", ["org_id"])
    op.create_index("ix_sop_assets_task_id", "sop_assets", ["task_id"])

    op.create_table(
        "asset_usage_stats",
        sa.Column("id", Uuid, primary_key=True),
        sa.Column("org_id", sa.String(64), nullable=False),
        sa.Column("site_id", sa.String(64), nullable=False),
        sa.Column("template_id", sa.String(64), nullable=False),
        sa.Column("template_version", sa.String(32), nullable=False),
        sa.Column("step", sa.String(64), nullable=False),
        sa.Column("asset_id", sa.String(64), nullable=False),
        sa.Column("asset_type", sa.String(32), nullable=False),
        sa.Column("use_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("org_id", "template_id", "template_version", "step", "asset_id", name="uq_asset_usage_scope"),
    )


def downgrade() -> None:
    op.drop_table("asset_usage_stats")
    op.drop_index("ix_sop_assets_task_id", table_name="sop_assets")
    op.drop_index("ix_sop_assets_org_id", table_name="sop_assets")
    op.drop_table("sop_assets")
    op.drop_index("ix_sop_tasks_org_id", table_name="sop_tasks")
    op.drop_table("sop_tasks")
