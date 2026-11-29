# VARSHA PROJECT 1 COMPLETE TECHNICAL AUDIT — BHOOMI

**Audited Directory:** `e:\project\VARSHA\Bhoomi zip\Bhoomi`  
**Audit Type:** Strict Read-Only Deep Technical Audit  
**Audit Date:** 2026-11-28  

---

## 1. Executive Project Identity

- **Project Name:** **BHOOMI** (*Teesta Corridor Terrain & Elevation Intelligence Command*)
- **Role / Scope:** Topographical intelligence microservice and interactive 4-screen inundation sensitivity simulator for the Teesta River Corridor (`26.10°N–28.10°N`, `87.70°E–89.10°E`, Sikkim to North Bengal).
- **Explicit Boundary:** Strictly a bare-earth terrain intelligence module (elevation, metric slope, morphological susceptibility), *not* a hydrodynamic flood or road-network routing system. Designed to feed downstream systems (`ANDHERA RADAR`, `FLOODWATCH AI`).

---

## 2. Complete Directory & Technology Stack Analysis

### 2.1 Directory Structure
- **Root (`Bhoomi/`):**
  - `config.py`: Central path, CRS (`EPSG:4326`, `EPSG:32645`, `EPSG:3857`), NoData (`-32768.0`), and logging configuration.
  - `package.json`: Node script wrapper (`npm run dev`, `npm run start`, `npm test`) invoking Python/Uvicorn/Pytest.
  - `requirements.txt`: Python dependencies (`numpy`, `scipy`, `pandas`, `geopandas`, `rasterio`, `shapely`, `matplotlib`, `folium`, `fastapi`, `uvicorn[standard]`, `pydantic`, `requests`, `httpx`, `pytest`, `pytest-cov`).
  - `Dockerfile` & `.dockerignore`: Multi-stage `python:3.12-slim-bookworm` container build with non-root user `bhoomi` (UID 10001) and `/health` healthcheck.
  - Documentation: `README.md`, `ARCHITECTURE.md`, `PRD.md`, `API_REFERENCE.md`, `DEPLOYMENT.md`, `CONTRIBUTING.md`.
- **Data (`data/`):**
  - `data/raw/srtm/downloaded_tiles/`: 12 `.tif` files (25.96 MB each). **9 unique tiles** (`N26E087`–`N28E089`) + **3 duplicate files** (`n26_e088_1arc_v3 (1).tif`, `(2).tif`, `n26_e089_1arc_v3 (1).tif`, ~78 MB redundant).
  - `data/processed/`: `teesta_elevation.tif` (30.01 MB, duplicate of `data/output/teesta_elevation.tif`), `slope_utm45n.tif` (143.71 MB), `sim_cache.npz` (1.05 MB precomputed 504×720 grid).
  - `data/output/`: `teesta_elevation.tif` (30.01 MB, 5040×7200, `EPSG:4326`), `slope.tif` (148.37 MB, 5040×7200, `EPSG:4326`).
- **Source (`src/`):**
  - `src/data_collection/`: `inspect_tiles.py` (tile deduplication & validation), `dem_validator.py` (raster integrity validator), `download_dem.py` (tile naming helper only).
  - `src/preprocessing/`: `build_dem.py` (mosaics & crops 9 SRTM tiles), `dem_preprocessor.py` (`DEMPreprocessor` class), `metadata_generator.py` (`MetadataGenerator`), `process_dem.py` (CLI wrapper).
  - `src/terrain_analysis/`: `analyze_terrain.py` (Horn's 8-neighbour metric slope in `EPSG:32645` + summary JSON), `regional_isolation_ranking.py` (5-zone deterministic isolation ranking), `elevation.py` (summary helper), `low_lying.py` (**stub**), `slope.py` (**stub**).
  - `src/visualization/`: `sim_grid.py` (10× downsampler to 504×720 + `minimum_filter` HAND proxy + 10 landmarks + 5 sectors), `generate_maps.py` (300 DPI Matplotlib PNGs), `static/index.html` (2,387-line monolithic SPA).
  - `src/api/`: `main.py` (FastAPI app, 11 routes), `terrain_service.py` (`TerrainQueryService` singleton + `_PILRasterSource` fallback).
- **Outputs (`outputs/`):**
  - `outputs/maps/`: `elevation_preview.png` (14.59 MB), `terrain_classification.png` (8.80 MB).
  - `outputs/metadata/`: `terrain_metadata.json`, `api_contract.json`.
  - `outputs/reports/`: `terrain_summary.json`, `isolation_ranking.json`, `isolation_ranking.csv`, `data_sources.md`.
- **Tests (`tests/`):**
  - `test_dem_validator.py` (7 tests), `test_dem_preprocessor.py` (3 tests), `test_metadata_generator.py` (2 tests), `test_outputs.py` (5 tests), `test_api.py` (15 tests), `verify_local_isolation.py` (standalone script).
- **Environment Artifact:** `venv/` is non-portable (hardcoded to `C:\Users\ARGHA SADHU\AppData\Local\Programs\Python\Python312\python.exe`). `.git` directory is absent.

### 2.2 Technology Stack
- **Backend:** Python (3.12 target; tested on 3.14.5), FastAPI, Uvicorn, Pydantic v2.
- **Geospatial:** Rasterio, NumPy, SciPy (`ndimage.convolve`, `ndimage.minimum_filter`), Shapely, GeoPandas, Pillow + `affine` (pure-Python GeoTIFF fallback).
- **Frontend:** Vanilla HTML5/CSS3/ES6+ JS in a single file (`src/visualization/static/index.html`), Leaflet 1.9.4 (CDN), Google Fonts (CDN), HTML5 Canvas (raster overlay + 2D transect chart).
- **Database:** None (stateless file-backed GeoTIFF + `.npz` + `.json` + in-memory singleton cache).

---

## 3. Architecture Analysis

```
[Raw SRTM 30m Tiles (9 unique)]
       │ (src/data_collection/inspect_tiles.py -> src/preprocessing/build_dem.py)
       ▼
[data/output/teesta_elevation.tif (5040x7200, EPSG:4326)]
       │ (src/terrain_analysis/analyze_terrain.py -> reproject EPSG:32645 -> Horn's slope)
       ▼
[data/output/slope.tif (5040x7200, EPSG:4326)]
       │
       ├──► [src/visualization/sim_grid.py] ──► [data/processed/sim_cache.npz (504x720)]
       │                                              │
       └──► [src/api/terrain_service.py] ◄────────────┘
                  │ (Preloaded 36.28M-cell NumPy arrays in memory + _PILRasterSource fallback)
                  ▼
            [src/api/main.py (FastAPI)] ──► [src/visualization/static/index.html (4-Screen Leaflet + Canvas)]
```

- **Backend Design:** Clean separation between offline raster pipeline (`src/preprocessing/`, `src/terrain_analysis/`) and online query microservice (`src/api/`). `TerrainQueryService` preloads both 5040×7200 arrays into RAM for sub-millisecond lookups. Includes `_PILRasterSource` fallback if `rasterio` C-extensions fail.
- **Frontend Design:** Single-file `index.html` renders a 2×2 synchronized Leaflet grid (`+0m`, `+6m`, `+18m`, custom `0–30m` slider), offscreen HTML5 Canvas water-rise rasterization, 9-sector local isolation inspector, and interactive 2D geodesic transect profile.
- **Auth & Deployment:** No authentication/authorization. Dockerized with multi-stage build and non-root user.

---

## 4. Feature-by-Feature Verification

| Feature | Implementation Location | Frontend ↔ Backend | Backend & Persistence | Status |
| :--- | :--- | :--- | :--- | :--- |
| **SRTM Tile Validation & Mosaicing** | `inspect_tiles.py`, `build_dem.py`, `dem_validator.py`, `dem_preprocessor.py` | Offline pipeline | Verified GeoTIFFs in `data/output/` | **VERIFIED WORKING** |
| **Metric Slope (Horn's Algorithm, UTM 45N)** | `analyze_terrain.py` | Offline pipeline | `slope.tif` + `terrain_summary.json` verified | **VERIFIED WORKING** |
| **Health & Metadata Endpoints** | `GET /health`, `GET /terrain/metadata` (`main.py`) | N/A (API) | Verified via direct handler & `test_outputs.py` | **VERIFIED WORKING** |
| **30m Point & Batch Terrain Query** | `GET /terrain/point`, `POST /terrain/batch` (`main.py`, `terrain_service.py`) | Point click in `index.html` -> `/terrain/point` | Verified (`Siliguri = 121.0m`, batch span `1448.0m`). Note: `window_radius` ignored in batch | **VERIFIED WORKING** (with minor bug) |
| **4-Screen Flood Sensitivity Grid** | `GET /simulation/grid` (`sim_grid.py`, `index.html`) | `fetch('/simulation/grid')` -> Canvas overlay | Verified 362,880 cells loaded from `sim_cache.npz` | **VERIFIED WORKING** |
| **Regional 5-Zone Isolation Ranking** | `GET /terrain/isolation-ranking` (`regional_isolation_ranking.py`) | N/A (API) | Verified 5 zones returned from `isolation_ranking.json` | **VERIFIED WORKING** |
| **Dynamic 9-Sector Local Isolation** | `GET /terrain/local-isolation` (`terrain_service.py`) | Click/landmark -> `/terrain/local-isolation` | Verified 9 sectors computed from 30m DEM/slope | **VERIFIED WORKING** |
| **2D Geodesic Elevation Transect** | `GET /terrain/transect` (`terrain_service.py`, `index.html`) | Line draw/preset -> `/terrain/transect` | Verified 120-sample Haversine profile (`2.928 km`) | **VERIFIED WORKING** |
| **RFC-7946 Settlements GeoJSON Export** | `GET /terrain/export-geojson` (`terrain_service.py`) | API / Download | Verified 10-feature `FeatureCollection` | **VERIFIED WORKING** |
| **Static Publication Maps** | `generate_maps.py` | Offline pipeline | `elevation_preview.png`, `terrain_classification.png` present | **IMPLEMENTED BUT UNVERIFIED** (not re-executed in audit) |
| **Standalone Low-Lying & Slope Modules** | `src/terrain_analysis/low_lying.py`, `slope.py` | Not wired | Log-only stubs returning a `Path` | **MOCK / HARDCODED** (Stubs) |

---

## 5. Code Quality & Security Audit

1. **Undefined `logger` Bug (`src/api/main.py:224`):** `get_isolation_ranking()` calls `logger.warning(...)` in an `except` block, but `logger` is never defined in `main.py` -> causes `NameError` if `isolation_ranking.json` fails to parse.
2. **Dropped Parameter (`src/api/main.py:195`):** `post_terrain_batch` accepts `request.window_radius` (`1..32`) in `BatchQueryRequest`, but calls `svc.query_batch(points_dict)` without passing `window_radius`.
3. **NoData Sentinel Mismatch:** `config.py` defines `SRTM_DEFAULT_NODATA = -32768.0`; `build_dem.py`, `analyze_terrain.py`, and `_PILRasterSource` use `-32767.0`; `ARCHITECTURE.md` states `-9999`.
4. **Missing CORS & Security Headers (`src/api/main.py`):** No `CORSMiddleware` is configured, preventing browser-based cross-origin integration (e.g., from JATAYU-AI). No rate limiting, authentication, or security headers (`CSP`, `X-Frame-Options`).
5. **Air-Gapped Claim Contradiction (`index.html` vs `DEPLOYMENT.md`):** `index.html` loads Leaflet CSS/JS from `unpkg.com`, fonts from `fonts.googleapis.com`, and basemap tiles from ArcGIS/OpenTopoMap/CartoDB—failing in true air-gapped environments.
6. **Non-Portable Virtual Environment & Storage Bloat:** `venv/` points to `C:\Users\ARGHA SADHU\...`; 3 duplicate raw SRTM tiles (~78 MB) and duplicate `data/processed/teesta_elevation.tif` (30 MB) remain on disk.
7. **Secrets:** No hardcoded secrets or credentials found.

---

## 6. Testing & Execution Audit

- **Non-API Unit & Deliverable Tests (`pytest tests/test_dem_validator.py tests/test_dem_preprocessor.py tests/test_metadata_generator.py tests/test_outputs.py -v`):**
  - **Result:** **17 / 17 PASSED** in `5.91s` (using system Python 3.14.5, since bundled `venv/` is broken).
- **API Integration Suite (`tests/test_api.py`, 15 tests):**
  - **Result:** **BLOCKED** under `fastapi.testclient.TestClient` on Python 3.14.5 + Starlette 1.10.0 + `httpx 0.28.1` (hangs indefinitely inside `TestClient` portal startup with `StarletteDeprecationWarning`).
  - **Direct Handler Verification:** All 8 API handler functions (`health`, `get_terrain_point`, `post_terrain_batch`, `get_simulation_grid`, `get_isolation_ranking`, `get_local_isolation`, `get_terrain_transect`, `export_terrain_geojson`) were invoked directly in Python and **all 8 succeeded** against the real 5040×7200 GeoTIFFs and `sim_cache.npz`.
- **Frontend:** No automated JS/UI tests; no `tsconfig` or linter (`index.html` is a single HTML file).

---

## 7. Completion & Maturity Assessment

| Dimension | Estimate | Evidence Basis |
| :--- | :--- | :--- |
| **Frontend Completion** | **85%** | Complete 4-screen Leaflet + Canvas UI, transect scrubber, and 9-sector inspector in `index.html`; lacks modularization, offline tile/JS bundling, and UI tests. |
| **Backend Completion** | **90%** | All 8 core endpoints + `TerrainQueryService` + offline raster pipeline work on real 30m SRTM data; minor `logger` and `window_radius` bugs + 2 leftover stub files. |
| **Database Completion** | **N/A (File-backed 95%)** | No relational DB required; GeoTIFFs, `.npz` cache, and JSON/CSV reports are all generated and verified. |
| **API Integration** | **90%** | Frontend consumes `/simulation/grid`, `/terrain/point`, `/terrain/local-isolation`, `/terrain/transect`; GeoJSON export ready for downstream; lacks CORS. |
| **Core Feature Completion** | **90%** | All PRD FR-1 through FR-5 features implemented and backed by real data. |
| **Testing** | **65%** | 17/17 unit/deliverable tests pass; 15 API tests exist but `TestClient` hangs on Python 3.14; 0 frontend tests. |
| **Security** | **50%** | No secrets exposed and non-root Docker user, but zero auth, zero rate-limiting, no CORS config, and `innerHTML` usage in `index.html`. |
| **Deployment Readiness** | **75%** | Clean multi-stage `Dockerfile` and `package.json` scripts, but broken `venv/` in repo and CDN dependencies in `index.html`. |
| **Overall Maturity** | **Demo-Ready / Pre-Production Prototype (~82%)** | High scientific and visual fidelity for its narrow scope; needs CORS, minor bug fixes, and offline asset bundling for production. |
