from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class SettlementModel(Base):
    __tablename__ = "settlements"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    short_name: Mapped[str] = mapped_column(String(80), nullable=False)
    aoi: Mapped[str] = mapped_column(String(64), ForeignKey("aoi_presets.id"), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(160), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
    population: Mapped[int] = mapped_column(Integer, nullable=False)
    elevation_m: Mapped[float] = mapped_column(Float, nullable=False)
    slope_deg: Mapped[float] = mapped_column(Float, nullable=False)
    local_thalweg_m: Mapped[float] = mapped_column(Float, nullable=False)
    height_above_thalweg_m: Mapped[float] = mapped_column(Float, nullable=False)
    elevation_zone: Mapped[str] = mapped_column(String(120), nullable=False)
    slope_regime: Mapped[str] = mapped_column(String(120), nullable=False)
    terrain_prediction: Mapped[str] = mapped_column(String(32), nullable=False)
    flood_risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    isolation_score: Mapped[int] = mapped_column(Integer, nullable=False)
    nightlight_drop_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    accessibility_score: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence_score: Mapped[int] = mapped_column(Integer, nullable=False)
    priority_tier: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    isolation_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    detour_km: Mapped[float] = mapped_column(Float, nullable=False)
    normal_travel_min: Mapped[int] = mapped_column(Integer, nullable=False)
    disrupted_travel_min: Mapped[int] = mapped_column(Integer, nullable=False)
    nearest_hospital: Mapped[str] = mapped_column(String(180), nullable=False)
    nearest_hospital_km: Mapped[float] = mapped_column(Float, nullable=False)
    nearest_hlz_id: Mapped[str] = mapped_column(String(64), nullable=False)
    flood_depth_m: Mapped[float] = mapped_column(Float, nullable=False)
    inundated_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
