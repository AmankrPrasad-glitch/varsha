from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.activity import ActivityEventModel
from app.models.settlement import SettlementModel
from app.repositories.settlement_repository import SettlementRepository
from app.schemas.activity import ActivityEventSchema
from app.schemas.settlement import SettlementSchema


def _to_settlement_schema(row: SettlementModel) -> SettlementSchema:
    return SettlementSchema(
        id=row.id,
        name=row.name,
        shortName=row.short_name,
        aoi=row.aoi,
        district=row.district,
        role=row.role,
        lat=row.lat,
        lon=row.lon,
        population=row.population,
        elevationM=row.elevation_m,
        slopeDeg=row.slope_deg,
        localThalwegM=row.local_thalweg_m,
        heightAboveThalwegM=row.height_above_thalweg_m,
        elevationZone=row.elevation_zone,
        slopeRegime=row.slope_regime,
        terrainPrediction=row.terrain_prediction,
        floodRiskScore=row.flood_risk_score,
        isolationScore=row.isolation_score,
        nightlightDropPct=row.nightlight_drop_pct,
        accessibilityScore=row.accessibility_score,
        confidenceScore=row.confidence_score,
        priorityTier=row.priority_tier,
        isolationStatus=row.isolation_status,
        detourKm=row.detour_km,
        normalTravelMin=row.normal_travel_min,
        disruptedTravelMin=row.disrupted_travel_min,
        nearestHospital=row.nearest_hospital,
        nearestHospitalKm=row.nearest_hospital_km,
        nearestHLZId=row.nearest_hlz_id,
        floodDepthM=row.flood_depth_m,
        inundatedPct=row.inundated_pct,
        rationale=row.rationale,
    )


def _to_activity_schema(row: ActivityEventModel) -> ActivityEventSchema:
    return ActivityEventSchema(
        id=row.id,
        timestamp=row.timestamp,
        module=row.module,
        severity=row.severity,
        message=row.message,
        settlementId=row.settlement_id,
    )


class SettlementService:
    def __init__(self, db: Session):
        self.repo = SettlementRepository(db)

    def list_settlements(self, aoi_id: Optional[str] = None) -> List[SettlementSchema]:
        return [_to_settlement_schema(r) for r in self.repo.list_all(aoi_id=aoi_id)]

    def get_settlement(self, settlement_id: str) -> Optional[SettlementSchema]:
        row = self.repo.get_by_id(settlement_id)
        return _to_settlement_schema(row) if row else None

    def list_activity(self) -> List[ActivityEventSchema]:
        return [_to_activity_schema(r) for r in self.repo.list_activity()]
