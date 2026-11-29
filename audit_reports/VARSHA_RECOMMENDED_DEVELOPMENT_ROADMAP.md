# VARSHA RECOMMENDED DEVELOPMENT ROADMAP

**Audit Date:** 2026-11-28  
**Scope:** Independent & Optional Integration Roadmap for **BHOOMI** and **JATAYU AI**  

---

## Track A: BHOOMI Stabilization & Production Hardening (1–2 Weeks)

### Phase A1: Immediate Bug & Consistency Fixes (Days 1–2)
1. **Fix `NameError` in `src/api/main.py`:** Import/configure `logger = configure_logging()` in `src/api/main.py` so `get_isolation_ranking()` fallback works cleanly.
2. **Fix `window_radius` in `post_terrain_batch`:** Pass `local_window_radius=request.window_radius` through `TerrainQueryService.query_batch()`.
3. **Unify NoData Sentinel:** Standardize on `-32767.0` (or `-32768.0`) across `config.py`, `build_dem.py`, `analyze_terrain.py`, `_PILRasterSource`, and `ARCHITECTURE.md`.
4. **Remove Dead Stubs & Duplicate Data:** Delete or implement `src/terrain_analysis/low_lying.py` and `slope.py`; remove the 3 duplicate SRTM tiles (`(1).tif`, `(2).tif`) and duplicate `data/processed/teesta_elevation.tif`; remove non-portable `venv/` from distribution.

### Phase A2: Security, CORS & Offline Air-Gapped Readiness (Days 3–5)
1. **Add `CORSMiddleware`** (configurable via `ALLOWED_ORIGINS` env var) and security headers (`X-Content-Type-Options`, `X-Frame-Options`).
2. **Bundle Local Frontend Assets:** Vendor `leaflet.js`, `leaflet.css`, and fonts into `src/visualization/static/vendor/` and add an offline/canvas-only basemap mode so `index.html` genuinely works air-gapped.
3. **Fix API Test Runner Compatibility:** Pin `starlette`/`httpx` versions in `requirements.txt` or migrate `tests/test_api.py` to `httpx.AsyncClient(transport=ASGITransport(app=app))` so all 32 tests run reliably on Python 3.12–3.14.

---

## Track B: JATAYU AI Stabilization & Production Readiness (3–5 Weeks)

### Phase B1: Critical Runtime & Packaging Fixes (Days 1–3)
1. **Fix `flood_engine.py:129` `NameError`:** Add `from app.engines.metadata_engine import metadata_engine` to `backend/app/engines/flood_engine.py`.
2. **Fix `backend/requirements.txt`:** Add `reportlab>=4.0.0` and `python-dotenv>=1.0.0`, and verify a clean `docker compose build` from scratch.
3. **Clean Repository Data Clutter:** Move/delete the 100+ `TEST_API_*` and `priority_run_*` artifacts from `backend/data/geojson/` and `backend/data/`, and add a `.gitignore` rule for generated test/run outputs.

### Phase B2: Offline Resilience, Test Fixtures & Frontend Verification (Weeks 1–2)
1. **Seed Baseline Teesta DEM & Sample SAR/VIIRS Fixtures:** Bundle or provide a deterministic bootstrap script for Teesta DEM so `terrain_engine.get_teesta_dem()` does not fail offline, and add mocked/fixture-backed tests for `test_flood_engine.py`, `test_nightlight_engine.py`, and `test_historical_stac.py` (separating `@pytest.mark.live` network tests from offline CI tests).
2. **Verify Frontend Build & Linting:** Install `frontend/node_modules`, run `npm run lint` (`oxlint`) and `npm run build` (`tsc -b && vite build`), and add Vitest/Playwright smoke tests for key pages (`OverviewPage`, `UnifiedCommandMapPage`, `FloodAnalysisPage`).

### Phase B3: Security, Auth & Scalability (Weeks 3–5)
1. **Add API Authentication & RBAC:** Protect mutating endpoints (`/api/aoi/*`, `/api/ingestion/*`, `/api/system/refresh-live`) with API key or JWT/OAuth2 bearer auth.
2. **Externalize CORS & Secrets:** Configure `ALLOWED_ORIGINS` via environment variables; remove wildcard methods/headers.
3. **Background Task Queue:** Move heavy synchronous operations (`/api/ingestion/trigger-all`, `/api/flood/analyze`, `/api/isolation/multimodal`) to background workers (e.g., FastAPI `BackgroundTasks` + job polling or Celery/Redis) to prevent HTTP request timeouts.

---

## Track C: Optional Cross-Project Integration (Post-Stabilization)
- **Recommended Pattern:** Keep **BHOOMI** and **JATAYU AI** as independent services. Add a `BhoomiTerrainAdapter` inside `JATAYU-AI/backend/app/engines/terrain_engine.py` that queries BHOOMI's 30m `teesta_elevation.tif` / `slope.tif` (or `/terrain/point`, `/terrain/export-geojson` REST API) as a high-resolution Tier-1 DEM source for the Teesta corridor, falling back to Copernicus GLO-90 for other Indian river basins.
