"""initial_schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-28 22:00:00
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "aoi_presets",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("short_name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("south_lat", sa.Float(), nullable=False),
        sa.Column("west_lon", sa.Float(), nullable=False),
        sa.Column("north_lat", sa.Float(), nullable=False),
        sa.Column("east_lon", sa.Float(), nullable=False),
        sa.Column("center_lat", sa.Float(), nullable=False),
        sa.Column("center_lon", sa.Float(), nullable=False),
        sa.Column("zoom", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "settlements",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("short_name", sa.String(length=80), nullable=False),
        sa.Column("aoi", sa.String(length=64), nullable=False),
        sa.Column("district", sa.String(length=120), nullable=False),
        sa.Column("role", sa.String(length=160), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column("population", sa.Integer(), nullable=False),
        sa.Column("elevation_m", sa.Float(), nullable=False),
        sa.Column("slope_deg", sa.Float(), nullable=False),
        sa.Column("local_thalweg_m", sa.Float(), nullable=False),
        sa.Column("height_above_thalweg_m", sa.Float(), nullable=False),
        sa.Column("elevation_zone", sa.String(length=120), nullable=False),
        sa.Column("slope_regime", sa.String(length=120), nullable=False),
        sa.Column("terrain_prediction", sa.String(length=32), nullable=False),
        sa.Column("flood_risk_score", sa.Integer(), nullable=False),
        sa.Column("isolation_score", sa.Integer(), nullable=False),
        sa.Column("nightlight_drop_pct", sa.Integer(), nullable=False),
        sa.Column("accessibility_score", sa.Integer(), nullable=False),
        sa.Column("confidence_score", sa.Integer(), nullable=False),
        sa.Column("priority_tier", sa.String(length=32), nullable=False),
        sa.Column("isolation_status", sa.String(length=32), nullable=False),
        sa.Column("detour_km", sa.Float(), nullable=False),
        sa.Column("normal_travel_min", sa.Integer(), nullable=False),
        sa.Column("disrupted_travel_min", sa.Integer(), nullable=False),
        sa.Column("nearest_hospital", sa.String(length=180), nullable=False),
        sa.Column("nearest_hospital_km", sa.Float(), nullable=False),
        sa.Column("nearest_hlz_id", sa.String(length=64), nullable=False),
        sa.Column("flood_depth_m", sa.Float(), nullable=False),
        sa.Column("inundated_pct", sa.Integer(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["aoi"], ["aoi_presets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_settlements_aoi", "settlements", ["aoi"])
    op.create_index("ix_settlements_priority_tier", "settlements", ["priority_tier"])
    op.create_index("ix_settlements_isolation_status", "settlements", ["isolation_status"])

    op.create_table(
        "activity_events",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("timestamp", sa.String(length=32), nullable=False),
        sa.Column("module", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("settlement_id", sa.String(length=64), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("activity_events")
    op.drop_index("ix_settlements_isolation_status", table_name="settlements")
    op.drop_index("ix_settlements_priority_tier", table_name="settlements")
    op.drop_index("ix_settlements_aoi", table_name="settlements")
    op.drop_table("settlements")
    op.drop_table("aoi_presets")
