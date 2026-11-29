# VARSHA — PHASE 3A: API CONTRACT & FRONTEND-BACKEND INTEGRATION PLAN

**Project Root:** `E:\project\VARSHA\VARSHA-DEMO`  
**Base Prefix:** `/api/v1`  

---

## 1. Integration Strategy (Non-Breaking)

The frontend (`VARSHA-DEMO`) will retain its `src/data/*.ts` hardcoded datasets as an **offline/demo fallback**. A thin service adapter (`src/services/apiClient.ts` in Phase 3B+) will optionally fetch from `/api/v1/*` when `VITE_API_BASE_URL` is configured, falling back gracefully to `src/data/*.ts` so **Demonstration Mode** is never broken.

---

## 2. Module-by-Module API Contract Mapping

| Module | Existing Dataset (`src/data/`) | Proposed Endpoint(s) | Request Schema | Response Schema | Backing Mode |
|---|---|---|---|---|---|
| **Health** | N/A | `GET /api/v1/health` | None | `{ status, version, mode, raster_loaded, db_ok }` | Genuine service check |
| **AOIs** | `settlements.ts` (`AOI_PRESETS`) | `GET /api/v1/aois`, `POST /api/v1/aois/active` | `{ aoi_id: AOIId }` | `AOIPreset[]` / `AOIPreset` | Seeded DB + config |
| **Settlements** | `settlements.ts` (`SETTLEMENTS`, `RECENT_ACTIVITY`) | `GET /api/v1/settlements?aoi=...`, `GET /api/v1/settlements/{id}`, `GET /api/v1/activity` | Query `aoi?: AOIId` | `Settlement[]`, `Settlement`, `ActivityEvent[]` | Seeded DB (BHOOMI/OSM aligned) |
| **BHOOMI Terrain** | `terrain.ts` | `GET /api/v1/terrain/summary`, `GET /api/v1/terrain/zones`, `GET /api/v1/terrain/transect?id=...`, `GET /api/v1/terrain/sectors?settlement_id=...` | Query params (`id`, `settlement_id`, `rise_m`) | `CorridorStats`, `TerrainZoneSummary[]`, `TransectPreset`, `NineSectorCell[]` | **Genuine BHOOMI algorithm** (when 30m TIFs mounted) / Seeded fallback |
| **Flood Analysis** | `flood.ts` | `GET /api/v1/flood/zones?aoi=...`, `GET /api/v1/flood/scenarios`, `POST /api/v1/flood/simulate` | `{ aoi_id, rise_m, severity? }` | `FloodPolygonZone[]`, `FloodScenarioStat[]`, `SARComparisonMetrics` | **Simulated** (Stage 1) -> **Genuine SAR/DEM** (Stage 2) |
| **Isolation Analysis** | `routes.ts` (`ROAD_CORRIDORS`), `settlements.ts` | `GET /api/v1/isolation/corridors?aoi=...`, `GET /api/v1/isolation/settlements?status=...` | Query `aoi`, `status` | `RoadCorridor[]`, `Settlement[]` | **Genuine NetworkX/Tobler** (JATAYU-adapted) / Seeded |
| **Priority Ranking** | `settlements.ts`, `scoring.ts` | `POST /api/v1/priority/rank` | `{ aoi_id, weights: { isolation, flood, nightlight, population }, tier? }` | `{ items: RankedSettlement[], weights_normalized }` | **Genuine deterministic weighted model** |
| **Rescue & HLZ** | `routes.ts` (`RESCUE_ROUTES`, `HLZ_SITES`) | `GET /api/v1/rescue/routes?aoi=...&mode=...`, `GET /api/v1/rescue/hlzs?aoi=...` | Query `aoi`, `mode` | `RescueRoute[]`, `HLZSite[]` | **Simulated** (Stage 1) -> **Genuine multimodal** (Stage 2) |
| **GloFAS River** | `glofas.ts` | `GET /api/v1/glofas/stations?aoi=...`, `GET /api/v1/glofas/stations/{id}` | Query `aoi` | `GloFASStation[]` | **Simulated seeded** (Stage 1) -> Open-Meteo cache (Stage 2) |
| **Night-Light** | `nightlight.ts` | `GET /api/v1/nightlight?aoi=...` | Query `aoi` | `{ metadata: VIIRSMetadata, records: NightlightRecord[] }` | **Simulated seeded** (Stage 1) -> VNP46A2 HDF5 (Stage 2) |
| **Satellites** | `satellites.ts` | `GET /api/v1/satellites/scenes?year=...` | Query `year?: number` | `SatelliteScene[]` | **Simulated seeded** (Stage 1) -> STAC metadata (Stage 2) |
| **Reconnaissance** | `reconnaissance.ts` | `GET /api/v1/reconnaissance?aoi=...&category=...` | Query `aoi`, `category` | `ReconAsset[]` | **Simulated bundled assets** |
| **SITREP Reports** | All datasets + `pdfExport.ts` | `POST /api/v1/sitrep/generate`, `GET /api/v1/sitrep/{id}/pdf` | `{ aoi_id, scenario_rise_m, weights, recommendations }` | JSON summary + binary `application/pdf` (ReportLab) | **Genuine server PDF** + existing client `jsPDF` preserved |

---

## 3. Compatibility Guarantee

Every response schema above mirrors the exact TypeScript interfaces in `src/types/index.ts` (`Settlement`, `TerrainZoneSummary`, `TransectPreset`, `NineSectorCell`, `FloodPolygonZone`, `RoadCorridor`, `RescueRoute`, `HLZSite`, `GloFASStation`, `NightlightRecord`, `SatelliteScene`, `ReconAsset`), ensuring 100% UI compatibility without redesigning any of the 12 frontend modules.
