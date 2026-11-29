# VARSHA — PHASE 3A: BACKEND ARCHITECTURE PLAN

**Project Root:** `E:\project\VARSHA\VARSHA-DEMO`  
**Task Type:** Read-Only Technical Audit & Backend Planning (No Implementation Yet)  

---

## 1. Reusable Capabilities Discovered in Original Projects

### 1.1 From Project 1 — BHOOMI (`E:\project\VARSHA\Bhoomi zip\Bhoomi`)
- **Verified Reusable Algorithms & Assets:**
  - `src/api/terrain_service.py` (`TerrainQueryService`): Preloaded 30m SRTM elevation (`5040×7200`, `EPSG:4326`) & slope raster queries (`query_point`, `query_batch`, `compute_local_isolation_sequence` 9-sector ranking, `sample_transect` Haversine cross-section, `export_settlements_geojson` RFC-7946), plus `_PILRasterSource` pure-Python GeoTIFF fallback.
  - `src/terrain_analysis/analyze_terrain.py`: Horn's 8-neighbour metric slope computation in projected UTM Zone 45N (`EPSG:32645`).
  - `src/visualization/sim_grid.py`: 10× downsampled `504×720` simulation grid with `scipy.ndimage.minimum_filter` HAND-proxy (`valley_diff`).
- **Caveats / Bugs to Avoid:** `src/api/main.py:224` undefined `logger`, ignored `window_radius` in `post_terrain_batch`, missing `CORSMiddleware`, and unimplemented Phase 1 stubs (`low_lying.py`, `slope.py`).

### 1.2 From Project 2 — JATAYU AI (`E:\project\VARSHA\JATAYU-AI\JATAYU-AI`)
- **Verified Reusable Algorithms & Modules:**
  - `app/engines/isolation_engine.py` & `gis_engine.py`: NetworkX road-network graph construction with Tobler's slope-impedance speed model and detour calculation.
  - `app/engines/priority_engine.py`: Deterministic weighted multi-criteria scoring (35/30/20/15) with independent confidence score separation.
  - `app/engines/raster_engine.py`: GeoTIFF reprojection, clipping, NDWI, Lee speckle filter, and Otsu thresholding.
  - `app/services/meteo_service.py` & `pdf_service.py`: Open-Meteo GloFAS telemetry caching and ReportLab SITREP PDF generation.
- **Incomplete / Blocked / Buggy Areas to Avoid:**
  - `flood_engine.py:129` `NameError: metadata_engine` not imported.
  - `requirements.txt` missing `reportlab` and `python-dotenv`.
  - Cold-start AWS S3 Copernicus DEM downloads & NASA `EARTHDATA_TOKEN` requirement without local fallback fixtures.

---

## 2. Recommended Backend Technology Stack

- **Framework:** Python 3.12 + **FastAPI** + **Uvicorn** + **Pydantic v2**.
- **Geospatial Core (Tiered):** `numpy`, `scipy`, `shapely`, `rasterio`, `networkx`, `pyproj` (with BHOOMI's `_PILRasterSource` fallback pattern on Windows).
- **Persistence:** SQLAlchemy 2.0 (or `sqlite3` repository abstraction) with Alembic migrations.
- **Security & Ops:** `CORSMiddleware` driven by `ALLOWED_ORIGINS` env var, API-key / JWT protection for mutating endpoints, structured logging, and `/api/v1/health` readiness probe.

---

## 3. Proposed Modular Backend Structure (`backend/`)

```text
backend/
├── app/
│   ├── main.py                  # FastAPI app, CORS, lifespan, /api/v1 mount
│   ├── core/
│   │   ├── config.py            # Pydantic BaseSettings (env vars, paths, CORS)
│   │   ├── logging.py           # Structured logger setup
│   │   └── security.py          # Optional API-key/JWT guard for mutating routes
│   ├── api/
│   │   └── v1/
│   │       ├── router.py        # Aggregates all v1 domain routers
│   │       ├── health.py
│   │       ├── aois.py
│   │       ├── settlements.py
│   │       ├── terrain.py
│   │       ├── flood.py
│   │       ├── isolation.py
│   │       ├── priority.py
│   │       ├── rescue.py
│   │       ├── glofas.py
│   │       ├── nightlight.py
│   │       ├── satellites.py
│   │       ├── reconnaissance.py
│   │       └── sitrep.py
│   ├── models/                  # ORM / table models (AOI, Settlement, Scene, Job, SitrepRun)
│   ├── schemas/                 # Pydantic v2 request/response schemas matching frontend types
│   ├── services/                # Business logic & BHOOMI/JATAYU-adapted algorithms
│   ├── repositories/            # Data access layer (DB + seeded demo/raster artifacts)
│   └── database/
│       ├── session.py           # Engine & session factory
│       └── seed.py              # Idempotent seeding from VARSHA-DEMO datasets
└── tests/                       # Pytest suite using httpx.AsyncClient + ASGITransport
```

---

## 4. Database Evaluation: SQLite vs. PostgreSQL (+ PostGIS)

| Criterion | SQLite (Stage 1) | PostgreSQL + PostGIS (Stage 2+) |
|---|---|---|
| **Setup & Portability** | Zero-config single file (`varsha.db`); ideal for local dev & demo | Requires external DB server / Docker container |
| **Spatial Queries** | Basic bounding-box filtering; geometry stored as GeoJSON text | Native `GEOMETRY` types, `ST_Intersects`, `GIST` spatial indexes |
| **Concurrency** | Single-writer lock (fine for low-traffic demo / read-heavy API) | Full MVCC multi-writer concurrency for multi-user ops |
| **Migration Path** | Clean via SQLAlchemy ORM + Alembic | Seamless upgrade by changing `DATABASE_URL` |

**Recommendation:** Use **SQLite** for Phase 3B/Stage 1 development behind a clean **Repository + SQLAlchemy** abstraction so the platform runs zero-config out-of-the-box, with a straightforward migration path to **PostgreSQL + PostGIS** when multi-user concurrency or native spatial indexing is required.
