export type PageId =
  | 'overview'
  | 'command-map'
  | 'bhoomi-terrain'
  | 'flood-analysis'
  | 'isolation'
  | 'priority'
  | 'rescue-hlz'
  | 'glofas'
  | 'nightlight'
  | 'satellite'
  | 'reconnaissance'
  | 'sitrep';

export type AOIId = 'teesta_full' | 'teesta_upper' | 'teesta_middle' | 'teesta_lower';

export interface AOIPreset {
  id: AOIId;
  name: string;
  shortName: string;
  description: string;
  bounds: [[number, number], [number, number]]; // [[south, west], [north, east]]
  center: [number, number];
  zoom: number;
}

export type RiskTier = 'CRITICAL' | 'HIGH' | 'MODERATE' | 'LOW';
export type IsolationStatus = 'ISOLATED' | 'RESTRICTED' | 'ACCESSIBLE';
export type TerrainPrediction = 'ISOLATED_LIKELY' | 'TERRAIN_SAFE';

export interface Settlement {
  id: string;
  name: string;
  shortName: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  district: string;
  role: string;
  lat: number;
  lon: number;
  population: number;
  elevationM: number;
  slopeDeg: number;
  localThalwegM: number;
  heightAboveThalwegM: number;
  elevationZone: string;
  slopeRegime: string;
  terrainPrediction: TerrainPrediction;
  floodRiskScore: number; // 0-100
  isolationScore: number; // 0-100
  nightlightDropPct: number; // 0-100
  accessibilityScore: number; // 0-100 (higher = worse access)
  confidenceScore: number; // 0-100
  priorityTier: RiskTier;
  isolationStatus: IsolationStatus;
  detourKm: number;
  normalTravelMin: number;
  disruptedTravelMin: number;
  nearestHospital: string;
  nearestHospitalKm: number;
  nearestHLZId: string;
  floodDepthM: number;
  inundatedPct: number;
  rationale: string;
}

export interface ActivityEvent {
  id: string;
  timestamp: string;
  module: string;
  severity: RiskTier;
  message: string;
  settlementId?: string;
}

export interface TransectPoint {
  distanceKm: number;
  elevationM: number;
  slopeDeg: number;
  label?: string;
}

export interface TransectPreset {
  id: string;
  name: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  start: [number, number];
  end: [number, number];
  thalwegM: number;
  maxSlopeDeg: number;
  reliefM: number;
  points: TransectPoint[];
}

export interface NineSectorCell {
  code: 'NW' | 'N' | 'NE' | 'W' | 'C' | 'E' | 'SW' | 'S' | 'SE';
  name: string;
  rank: number;
  stage: string;
  meanElevM: number;
  p10ElevM: number;
  meanSlopeDeg: number;
  steepAreaPct: number;
  deltaThalwegM: number;
  criticalRiseDisplay: string;
  prediction: TerrainPrediction;
  mechanism: string;
}

export interface TerrainZoneSummary {
  id: string;
  rank: number;
  stage: string;
  name: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  meanElevM: number;
  meanSlopeDeg: number;
  steepPct: number;
  lowLyingPct: number;
  hlzSafePct: number;
  areaSqKm: number;
  prediction: TerrainPrediction;
  mechanism: string;
}

export interface FloodPolygonZone {
  id: string;
  name: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  severity: 'SEVERE' | 'HIGH' | 'MODERATE';
  areaSqKm: number;
  meanDepthM: number;
  confidencePct: number;
  sarBackscatterDb: number;
  coordinates: [number, number][];
}

export interface FloodScenarioStat {
  riseM: number;
  label: string;
  submergedSqKm: number;
  submergedPct: number;
  affectedSettlements: number;
  severedRoadsKm: number;
  confidencePct: number;
}

export interface RoadCorridor {
  id: string;
  name: string;
  highwayClass: 'NH-10 Trunk' | 'NH-31 Arterial' | 'State Highway' | 'Mountain Link';
  aoi: Exclude<AOIId, 'teesta_full'>;
  status: 'SEVERED' | 'RESTRICTED' | 'OPEN';
  lengthKm: number;
  floodedSegmentsCount: number;
  detourRequiredKm: number;
  reason: string;
  coordinates: [number, number][];
}

export interface RescueRoute {
  id: string;
  settlementId: string;
  settlementName: string;
  mode: 'ROAD' | 'RAIL_ROAD' | 'AIR_HLZ';
  status: 'RECOMMENDED' | 'CAUTION' | 'BLOCKED_PRIMARY';
  originName: string;
  destinationName: string;
  distanceKm: number;
  estimatedMin: number;
  hlzId?: string;
  notes: string;
  coordinates: [number, number][];
}

export interface HLZSite {
  id: string;
  name: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  lat: number;
  lon: number;
  elevationM: number;
  slopeDeg: number;
  suitabilityScore: number; // 0-100
  padDiameterM: number;
  surfaceType: string;
  status: 'PRIMARY_READY' | 'SECONDARY' | 'STANDBY';
  nearbySettlementIds: string[];
}

export interface GloFASStation {
  id: string;
  name: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  lat: number;
  lon: number;
  currentDischargeM3s: number;
  peakForecastM3s: number;
  threshold2Yr: number;
  threshold5Yr: number;
  threshold20Yr: number;
  alertLevel: RiskTier;
  series: {
    day: string;
    type: 'HISTORICAL' | 'FORECAST';
    dischargeM3s: number;
    ensembleMinM3s: number;
    ensembleMaxM3s: number;
  }[];
}

export interface NightlightRecord {
  settlementId: string;
  settlementName: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  lat: number;
  lon: number;
  preRadianceNW: number;
  postRadianceNW: number;
  dropPct: number;
  cloudCoverPct: number;
  qualityFlag: 'HIGH_QUALITY' | 'PARTIAL_CLOUD' | 'LUNAR_GLARE_MASKED';
  severity: RiskTier;
  estimatedAffectedPop: number;
}

export interface SatelliteScene {
  id: string;
  sensor: 'Sentinel-1 C-SAR' | 'Sentinel-2 L2A' | 'NASA VIIRS DNB';
  passDate: string;
  year: number;
  cloudCoverPct: number;
  resolutionM: number;
  aoi: Exclude<AOIId, 'teesta_full'> | 'teesta_full';
  changeSummary: string;
  waterGainPct: number;
  bandMode: string;
  bounds: [[number, number], [number, number]];
  footprint: [number, number][];
  accentColor: string;
}

export interface ReconAsset {
  id: string;
  title: string;
  settlementId: string;
  settlementName: string;
  aoi: Exclude<AOIId, 'teesta_full'>;
  lat: number;
  lon: number;
  capturedDate: string;
  sourceLabel: string;
  category: 'BRIDGE_SEVERANCE' | 'GORGE_LANDSLIDE' | 'FLOODPLAIN_INUNDATION' | 'HLZ_PLATFORM';
  elevationM: number;
  distanceToHazardKm: number;
  summary: string;
  svgTheme: 'bridge' | 'landslide' | 'floodplain' | 'hlz';
}
