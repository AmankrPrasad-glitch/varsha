# VARSHA — PHASE 3A: FINAL DISCOVERY REPORT

**Project Root:** `E:\project\VARSHA\VARSHA-DEMO`  
**Audit Type:** Read-Only Technical Audit & Backend Implementation Planning  
**Date:** 2026-11-28  

---

## 1. Map API-Key Error Root Cause & Recommended Solution

- **Root Cause:** `VarshaMap.tsx` uses **CARTO** (`basemaps.cartocdn.com`), **Esri ArcGIS** (`server.arcgisonline.com`), and **OpenTopoMap** (`tile.opentopomap.org`). **None** of these require an API key, and no Mapbox/MapTiler/Google Maps keys exist. Live network probing showed `cartocdn` and `arcgisonline` timed out under Python `urllib` (while `opentopomap` and `openstreetmap` returned `HTTP 200 image/png`), and in Chrome `OfflineGridFallbackLayer` only activates when `tileErrors >= 4` via `tileerror` (remaining inactive on HTTP 200 responses or `<4` failures).
- **Recommended Solution:** Use **OpenStreetMap** (`tile.openstreetmap.org`) with dark-mode CSS styling / **OpenTopoMap** as reliable no-key basemaps, reset `tileErrors` when switching basemaps, and expose a manual **"Offline Grid"** mode toggle in `VarshaMap.tsx` (in Phase 3B).

---

## 2. Backend Technology & Database Recommendations

- **Backend Technology:** **Python 3.12 + FastAPI + Uvicorn + Pydantic v2**, leveraging `numpy`, `scipy`, `rasterio` (with `_PILRasterSource` fallback), `shapely`, `networkx`, and `reportlab`.
- **Database Recommendation:** **SQLite** for Stage 1 via **SQLAlchemy 2.0 + Alembic** repository abstraction (zero-config, portable single-file DB seeded from `VARSHA-DEMO` datasets), with a clean migration path to **PostgreSQL + PostGIS** in Stage 2+ for concurrent multi-user writes and native `GEOMETRY` spatial queries.

---

## 3. Reusable Capabilities from Original Projects (Read-Only Verified)

- **From BHOOMI (`E:\project\VARSHA\Bhoomi zip\Bhoomi`):**
  - `TerrainQueryService` (`src/api/terrain_service.py`): 30m SRTM elevation/slope queries, 9-sector local isolation, Haversine 2D transect, RFC-7946 GeoJSON export, and `_PILRasterSource` fallback.
  - `analyze_terrain.py`: Horn's metric slope in UTM Zone 45N (`EPSG:32645`).
  - `sim_grid.py`: 504×720 downsampling + `minimum_filter` HAND-proxy (`valley_diff`).
- **From JATAYU AI (`E:\project\VARSHA\JATAYU-AI\JATAYU-AI`):**
  - `isolation_engine.py` & `gis_engine.py`: NetworkX road graph with Tobler's slope-impedance routing.
  - `priority_engine.py`: Deterministic 35/30/20/15 weighted scoring with independent confidence index.
  - `raster_engine.py`, `meteo_service.py`, `pdf_service.py`: Raster clipping/Otsu, GloFAS caching, and ReportLab PDF generation.

---

## 4. Module-by-Module Backend Roadmap & Implementation Order

1. **Stage 1 — Core Skeleton & Persistence:** `backend/app/main.py`, `core/config.py`, `database/session.py` (SQLite), `models/`, `schemas/`, `api/v1/health.py`, `aois.py`, `settlements.py` (seeded with the exact 11 settlements & 4 AOIs).
2. **Stage 2 — Terrain, Isolation & Priority Engines (Genuine Algorithms):**
   - Port BHOOMI's `TerrainQueryService` + `_PILRasterSource` into `services/terrain_service.py` (`api/v1/terrain.py`).
   - Port JATAYU AI's `priority_engine.py` into `services/priority_service.py` (`api/v1/priority.py`).
   - Port JATAYU AI's `isolation_engine.py` into `services/isolation_service.py` (`api/v1/isolation.py`, `rescue.py`).
3. **Stage 3 — Simulated-First Domain Endpoints & Server SITREP PDF:**
   - Implement `flood.py`, `glofas.py`, `nightlight.py`, `satellites.py`, `reconnaissance.py` backed by seeded DB/JSON records (preserving exact `src/types/index.ts` contracts), and `sitrep.py` (ReportLab PDF).
4. **Stage 4 — Frontend Optional API Adapter:** Add `VITE_API_BASE_URL`-gated fetch adapter in `VARSHA-DEMO` with automatic fallback to `src/data/*.ts` so Demonstration Mode remains 100% intact.

---

## 5. Risks & Dependencies

- **Risk 1 — Raster File Size & Portability:** BHOOMI's 30m GeoTIFFs (`~178 MB`) must be mounted cleanly without breaking lightweight deployments (`_PILRasterSource` fallback mitigates GDAL DLL issues on Windows).
- **Risk 2 — Buggy Upstream Code:** Do not copy JATAYU AI's `flood_engine.py:129` (`NameError: metadata_engine`) or incomplete `requirements.txt` (missing `reportlab`, `python-dotenv`).
- **Risk 3 — External Network/API Blocks:** Keep Stage 1–3 endpoints 100% functional offline using seeded data before enabling optional live STAC/Open-Meteo/Earthdata sync.

---

## 6. Deliverables Index

- [PHASE_3A_MAP_API_DIAGNOSIS.md](file:///e:/project/VARSHA/VARSHA-DEMO/docs/PHASE_3A_MAP_API_DIAGNOSIS.md)
- [PHASE_3A_BACKEND_ARCHITECTURE.md](file:///e:/project/VARSHA/VARSHA-DEMO/docs/PHASE_3A_BACKEND_ARCHITECTURE.md)
- [PHASE_3A_API_CONTRACT_PLAN.md](file:///e:/project/VARSHA/VARSHA-DEMO/docs/PHASE_3A_API_CONTRACT_PLAN.md)
- [PHASE_3A_FINAL_DISCOVERY_REPORT.md](file:///e:/project/VARSHA/audit_reports/PHASE_3A_FINAL_DISCOVERY_REPORT.md)

**Status:** Phase 3A complete. Awaiting explicit authorization before beginning Phase 3B implementation.
