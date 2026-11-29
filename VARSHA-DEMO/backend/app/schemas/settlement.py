from pydantic import BaseModel, ConfigDict


class SettlementSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    shortName: str
    aoi: str
    district: str
    role: str
    lat: float
    lon: float
    population: int
    elevationM: float
    slopeDeg: float
    localThalwegM: float
    heightAboveThalwegM: float
    elevationZone: str
    slopeRegime: str
    terrainPrediction: str
    floodRiskScore: int
    isolationScore: int
    nightlightDropPct: int
    accessibilityScore: int
    confidenceScore: int
    priorityTier: str
    isolationStatus: str
    detourKm: float
    normalTravelMin: int
    disruptedTravelMin: int
    nearestHospital: str
    nearestHospitalKm: float
    nearestHLZId: str
    floodDepthM: float
    inundatedPct: int
    rationale: str
