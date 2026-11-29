# VARSHA CRITICAL ISSUES AND RISKS REGISTER

**Audit Date:** 2026-11-28  
**Scope:** Project 1 (`Bhoomi zip\Bhoomi`) & Project 2 (`JATAYU-AI\JATAYU-AI`)  

---

## 1. Critical & High-Severity Issues — JATAYU AI (Project 2)

| ID | Severity | Location | Issue & Technical Evidence | Operational Risk |
| :--- | :--- | :--- | :--- | :--- |
| **J-01** | **CRITICAL** | `backend/app/engines/flood_engine.py:129` | `_resolve_tif()` calls `metadata_engine.get_scene_record(scene_id)`, but `metadata_engine` is **never imported** in `flood_engine.py`. Verified via `test_sar_hlz_glofas.py` and `test_system_integration.py` failing with `NameError: name 'metadata_engine' is not defined`. | Any SAR flood analysis referencing a scene registered in SQLite crashes with HTTP 500 / `NameError`. |
| **J-02** | **CRITICAL** | `backend/requirements.txt` vs `backend/app/services/pdf_service.py:12`, `backend/app/config.py:8` | `reportlab` (used for SITREP PDF generation) and `python-dotenv` (used in `config.py` at import time) are **missing from `backend/requirements.txt`**. | Clean Docker builds (`Dockerfile` runs `pip install -r backend/requirements.txt`) and fresh virtualenvs will fail immediately on startup (`ModuleNotFoundError: No module named 'dotenv'`). |
| **J-03** | **HIGH** | `backend/app/engines/terrain_engine.py:68-86` & `backend/data/geotiff/` | No Copernicus DEM GeoTIFF is bundled in `backend/data/geotiff/`. At runtime, `get_active_dem()` attempts live AWS S3 downloads (`copernicus-dem-90m.s3.amazonaws.com`). Verified offline: 14+ tests fail with `FileNotFoundError`. | Cold-start failure in air-gapped, offline, or S3-throttled disaster environments for Flood, HLZ, Multimodal Rescue, and Overview endpoints. |
| **J-04** | **HIGH** | `backend/app/main.py` & `backend/app/api/*.py` | **Zero authentication or authorization** across all 14 API routers, including state-mutating endpoints (`POST /api/aoi/custom`, `POST /api/ingestion/trigger-all`, `POST /api/ingestion/clear/{service_id}`). | Any network-reachable client can clear caches, overwrite active AOIs, or trigger expensive external API/disk operations. |
| **J-05** | **HIGH** | `backend/app/engines/nightlight_engine.py:144-152, 448` | Requires `EARTHDATA_TOKEN` and local VNP46A2 `.h5` granules; all 8 tests in `test_nightlight_engine.py` fail when unconfigured. | Night-light outage module is non-functional until NASA Earthdata credentials are provisioned and granules are ingested. |
| **J-06** | **MEDIUM** | `backend/app/main.py:68-83` | `CORSMiddleware` hardcodes `localhost` / `127.0.0.1` origins with `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`. | Blocks browser requests if frontend is hosted on any non-localhost domain; overly permissive method/header policy. |
| **J-07** | **MEDIUM** | `backend/data/geojson/` & `frontend/node_modules/` | 100+ leftover test/run GeoJSON/CSV artifacts (`flood_TEST_API_*`, `emergency_priorities_priority_run_*`) pollute `backend/data/`. `frontend/node_modules/` is absent, blocking `tsc`/`oxlint` checks without `npm install`. | Repository bloat, stale test artifacts mixed with operational data, and unverified frontend buildability in-place. |

---

## 2. Critical & High-Severity Issues — BHOOMI (Project 1)

| ID | Severity | Location | Issue & Technical Evidence | Operational Risk |
| :--- | :--- | :--- | :--- | :--- |
| **B-01** | **HIGH** | `src/api/main.py:224` | `get_isolation_ranking()` calls `logger.warning(...)` when `ISOLATION_JSON` fails to load, but **`logger` is never defined** in `src/api/main.py`. | Raises `NameError: name 'logger' is not defined` instead of falling back to `generate_isolation_ranking()`. |
| **B-02** | **HIGH** | `src/api/main.py` (Global) | **No `CORSMiddleware`**, no authentication, no rate limiting, and no security headers. | Browser-based downstream platforms (e.g., JATAYU AI frontend) cannot call BHOOMI APIs directly due to CORS blocking. |
| **B-03** | **HIGH** | `src/visualization/static/index.html:9-14, 1427, 1501-1504` | Loads Leaflet JS/CSS from `unpkg.com`, fonts from `fonts.googleapis.com`, and basemap tiles from ArcGIS/OpenTopoMap/CartoDB. | Contradicts the "air-gapped field deployment" capability in `DEPLOYMENT.md`—UI map fails to initialize without internet. |
| **B-04** | **MEDIUM** | `src/api/main.py:195` | `post_terrain_batch()` accepts `request.window_radius` in `BatchQueryRequest` (`ge=1, le=32`), but calls `svc.query_batch(points_dict)` without passing `window_radius`. | API silently ignores user-specified `window_radius` in batch queries. |
| **B-05** | **MEDIUM** | `config.py:65` vs `build_dem.py:47` vs `ARCHITECTURE.md:56` | NoData sentinel mismatch: `config.py` uses `-32768.0`, `build_dem.py`/`analyze_terrain.py`/`_PILRasterSource` use `-32767.0`, and `ARCHITECTURE.md` documents `-9999`. | Risk of void pixels leaking into downstream calculations if consumers rely on `config.SRTM_DEFAULT_NODATA` or docs. |
| **B-06** | **MEDIUM** | `tests/test_api.py` & `venv/` | Bundled `venv/` is hardcoded to `C:\Users\ARGHA SADHU\...` (broken). Under Python 3.14.5 + Starlette 1.10.0, `TestClient` hangs indefinitely on `test_01`. | CI/CD and local test execution via `npm test` / `pytest tests/test_api.py` hang on Python 3.14 environments. |
| **B-07** | **LOW** | `src/terrain_analysis/low_lying.py`, `slope.py`, `data/raw/srtm/` | `low_lying.py` and `slope.py` are unimplemented Phase 1 stubs. `data/raw/srtm/downloaded_tiles/` has 3 duplicate `.tif` files (~78 MB); `data/processed/teesta_elevation.tif` duplicates `data/output/teesta_elevation.tif` (30 MB). | Confusion for maintainers and ~108 MB of unnecessary storage bloat. |
