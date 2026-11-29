# VARSHA — Phase 3C, Stage 2: Terrain Intelligence Backend — Detailed Implementation Blueprint

**Project:** `E:\project\VARSHA\VARSHA-DEMO`  
**Phase / Stage:** Phase 3C, Stage 2 (Implementation Planning Only — Final Technical Revision)  
**Reference:** `E:\project\VARSHA\VARSHA-DEMO\docs\PHASE_3C_STAGE_1_TERRAIN_DISCOVERY_REPORT.md`  
**Authorization Scope:** Planning only. Zero source code, raster, dependency, database, or original-project modifications.

---

## 1. Architecture Overview

Phase 3C extends the accepted Phase 3B FastAPI backend (`E:\project\VARSHA\VARSHA-DEMO\backend`) with a read-only, raster-backed **Terrain Intelligence Subsystem** sourced from the verified BHOOMI GeoTIFF datasets (`teesta_elevation.tif` and `slope.tif`).

### Architectural Principles
1. **Strict Read-Only Raster Access:** Rasters are never mutated, copied into `VARSHA-DEMO` during Phase 3C, or modified at runtime.
2. **Synchronous Route & Service Execution:** Consistent with Phase 3B (`backend/app/main.py` and `backend/app/api/v1/router.py`), all terrain endpoints will use synchronous `def` FastAPI route handlers backed by a thread-safe singleton `RasterStore` / terrain service layer, avoiding `asyncio` / Python 3.14 Windows sandbox issues.
3. **Explicit Data Provenance & Uniform Fallback Policy:** Every terrain API response carries an explicit, mutually exclusive `data_source` field (`RASTER_DERIVED`, `DEMO_SEEDED`, or `UNAVAILABLE`). Existing `settlements` records in `backend/data/varsha.db` and `src/data/settlements.ts` are **never** silently overwritten or mixed with raster-sampled values.
4. **Rasterio Windowed Reads as Supported Production Backend:** `rasterio` windowed reads (`window=Window(...)`) are the sole supported production backend for point queries, transects, and local 9-sector isolation neighborhoods so runtime RAM avoids eagerly loading the full `290.30 MB` uncompressed float32 footprint.
5. **Fail-Closed Explicit Configuration & Uniform `503` Unavailable Contract:** If `TERRAIN_DATA_DIR` is explicitly set and fails validation, `RasterStore` fails closed to `UNAVAILABLE` without falling back to `backend/data/raster/`. All six `/api/v1/terrain/*` endpoints return `503 Service Unavailable` when neither verified raster data nor an explicitly enabled eligible fallback is available.

### High-Level Component Diagram

```text
FastAPI App (backend/app/main.py)
 └── api_v1_router (/api/v1)
      ├── /health, /aois, /settlements, /activity   (Phase 3B - unchanged)
      └── /terrain/*                                (Phase 3C - new)
           ├── RasterMetadataService (/status - optional diagnostics)
           ├── ElevationService (/elevation)
           ├── SlopeService (/slope)
           ├── TerrainSummaryService (/summary)
           ├── TerrainZoneService (/zones)
           ├── TransectService (/transect)
           └── NineSectorIsolationService (/isolation-9sector)
                └── RasterStore (thread-safe singleton, per-handle threading.Lock)
                     ├── Production Backend: rasterio (tiled/windowed reads, CRS/NoData aware)
                     └── Legacy Diagnostic Mode (disabled by default): _PILRasterSource
                          └── Fail-Closed Storage Resolver (TERRAIN_DATA_DIR OR bundled backend/data/raster/)
```

---

## 2. Raster Storage Design

### 2.1 Fail-Closed Dual-Source Resolution
The `Settings` class in `backend/app/core/config.py` will add optional raster configuration fields:
- `TERRAIN_DATA_DIR: Path | None = None` (env var `TERRAIN_DATA_DIR`)
- `TERRAIN_VERIFY_CHECKSUMS: bool = True` (env var `TERRAIN_VERIFY_CHECKSUMS`)
- `TERRAIN_ALLOW_PILLOW_FALLBACK: bool = False` (env var `TERRAIN_ALLOW_PILLOW_FALLBACK` — **disabled by default**; legacy diagnostic mode only)
- `TERRAIN_PREFER_DEMO_FALLBACK: bool = False` (env var `TERRAIN_PREFER_DEMO_FALLBACK`)

**Fail-Closed Resolution Rules:**
1. **Explicit External Directory (`TERRAIN_DATA_DIR` set and non-empty):**
   - Resolve `TERRAIN_DATA_DIR` (checking `<dir>/teesta_elevation.tif` first, then `<dir>/output/teesta_elevation.tif`).
   - **Fail-Closed Guarantee:** If the explicitly configured directory is missing, unreadable, missing required rasters, fails metadata validation, or fails SHA-256 verification, `RasterStore` transitions directly to `UNAVAILABLE`, records the exact `selected_dir` and `failure_reason` in `raster_status`, and **never** silently falls back to `backend/data/raster/`.
2. **Bundled Portable Directory (`TERRAIN_DATA_DIR` unset/empty):**
   - Check `Settings.DATA_DIR / "raster"` (`E:\project\VARSHA\VARSHA-DEMO\backend\data\raster`).
   - If missing or invalid, transition to `UNAVAILABLE` with `selected_dir` and `failure_reason` recorded.
3. **Startup Behavior:** Missing or invalid rasters never crash FastAPI startup; Phase 3B endpoints remain operational.

### 2.2 Required & Optional Raster Inventory

| Role | Filename | Required | Grid, Block Layout & CRS | Expected SHA-256 |
|---|---|---|---|---|
| Primary DEM | `teesta_elevation.tif` | **Yes** | `5040x7200`, `float32`, tiled `256x256` LZW, `EPSG:4326`, nodata `-32767.0` | `3dec0e0aeaa8646fe48606fa0388935e3d38201d3b871c8534ff7b7802f1a5a0` |
| Primary Slope | `slope.tif` | **Yes** | `5040x7200`, `float32`, tiled `256x256` LZW, `EPSG:4326`, nodata `-32767.0` | `26cd93f87616c34060f079dbe6cc6058bc66e218b76b0fc28c5b4737fa4f2b36` |
| Metric Slope (Reference) | `slope_utm45n.tif` | No (optional) | `4709x7438`, `float32`, `EPSG:32645`, `30.0m` | `a82cd15c5da5066a22b95ff72ada93eeddccc8d91d90ea4e6e60b3a8c596cf9b` |

### 2.3 Checksum Validation Lifecycle & Metadata Checks
1. **Lifecycle States:** `UNCONFIGURED` -> `MISSING_DIR` / `MISSING_FILE` / `UNREADABLE` / `INVALID_CHECKSUM` / `INVALID_METADATA` -> `READY`.
2. **Initialization / First-Resolution Check:**
   - Verify `os.path.isfile(p)` and `os.access(p, os.R_OK)`. Open files strictly read-only (`rasterio.open(path, mode="r")`).
   - When `TERRAIN_VERIFY_CHECKSUMS=True`, compute streaming SHA-256 (`64 KiB` chunks) **once** during initialization/reload and compare against `EXPECTED_RASTER_SHA256`.
   - **Mismatch Behavior:** Transition state to `INVALID_CHECKSUM` (`UNAVAILABLE`), record `selected_dir` and `failure_reason`, and refuse to serve `RASTER_DERIVED` data.
   - **Custom/Future Rasters:** If `TERRAIN_VERIFY_CHECKSUMS=False` (non-production testing), skip hash enforcement and log a `WARNING` with the computed SHA-256.
3. **Runtime Caching of Verification:** Once `READY`, SHA-256 is not recomputed per HTTP request. An explicit `RasterStore.reload()` method re-runs path resolution, checksum validation, and invalidates cached summaries.
4. **Geospatial Metadata Validation:** Verify `width == 5040`, `height == 7200`, `count == 1`, `dtype == float32`, `crs == EPSG:4326`, and matching `transform` / `bounds` between `teesta_elevation.tif` and `slope.tif` so pixel `(row, col)` indices align 1:1.

### 2.4 Environment Configuration (`.env.example` in Phase 3C Implementation)
```ini
# Optional path to external BHOOMI raster directory (read-only)
# Example: E:\project\VARSHA\Bhoomi zip\Bhoomi\data\output
TERRAIN_DATA_DIR=
TERRAIN_VERIFY_CHECKSUMS=true
TERRAIN_ALLOW_PILLOW_FALLBACK=false
TERRAIN_PREFER_DEMO_FALLBACK=false
```

---

## 3. Memory & Performance Design

### 3.1 Memory Footprint & Tiled Block I/O Semantics
- `teesta_elevation.tif`: `5040 x 7200 x 4 bytes (float32)` = `145,152,000` bytes (`~145.15 MB` uncompressed).
- `slope.tif`: `5040 x 7200 x 4 bytes (float32)` = `145,152,000` bytes (`~145.15 MB` uncompressed).
- **Combined Full-Array Footprint:** `290,304,000` bytes (`~290.30 MB`), excluding NumPy temporary buffers.
- **Rasterio `1×1` Window Semantics (Tiled GeoTIFFs):** Both `teesta_elevation.tif` and `slope.tif` are LZW-compressed **tiled GeoTIFFs** with `block_shapes = [(256, 256)]`. A `1×1` `Window(col, row, 1, 1)` call returns a `1×1` `float32` NumPy array (`4 bytes` of returned payload), **not** `4 bytes` of disk I/O: GDAL must read and LZW-decompress at least the enclosing `256 × 256` tile (`262,144 bytes = 256 KiB` uncompressed per tile per raster) into the GDAL block cache (`GDAL_CACHEMAX`, bounded via `rasterio.Env(GDAL_CACHEMAX=32)` MB in Phase 3C).
- **Pillow (`_PILRasterSource`) Memory Caveat:** BHOOMI's `_PILRasterSource.read()` executes `np.array(self._img, dtype=np.float32)` on first read, loading the entire `145.15 MB` array per raster (`~290.30 MB` combined) into RAM. Because of this, Pillow fallback is **disabled by default** and excluded from the `< 120 MB` production memory target.

### 3.2 Lazy Loading, Thread-Safety, Transect Budget & Summary Cache
- **Lazy Initialization & Double-Checked Locking:** Do **not** load raster arrays during FastAPI `lifespan` startup. `RasterStore` uses `_init_lock = threading.Lock()` for thread-safe lazy initialization of metadata, checksum state, and read-only `rasterio` handles.
- **Per-Dataset Read Locks:** Because GDAL/`rasterio` dataset handles are not guaranteed thread-safe for concurrent `.read()` calls across FastAPI's AnyIO worker threadpool, each open handle (`_elev_ds`, `_slope_ds`) is guarded by its own `threading.Lock()` (`_elev_lock`, `_slope_lock`) around `.index()` and `.read(window=...)`.
- **Windowed `rasterio` Reads & Strict Combined Per-Request Budget:**
  - `elevation` / `slope` point query: `1×1` pixel `Window(col, row, 1, 1)` (`4 bytes` returned NumPy payload; `256 KiB` tile decode in GDAL cache).
  - `isolation-9sector` query (`radius_km` default `5.0 km`): at `~30m/px`, `10 km × 10 km` is `~333 × 333` pixels = `~444 KB` per raster (`~888 KB` combined).
  - `transect` query (`10..500` samples): **Strict combined per-request window budget of `8 MB` across both rasters (`4 MB` = `~1.04M` pixels per raster)**. If the transect's bounding-box window exceeds `4 MB` per raster (`8 MB` combined), `TransectService` falls back to per-sample `1×1` windowed reads. Multi-pixel window allocations exceeding `1 MB` combined are additionally gated by a process-wide `threading.BoundedSemaphore(4)` so concurrent large-window requests are capped at `4 × 8 MB = 32 MB` simultaneous allocation.
- **Summary-Cache Behavior:**
  - `TerrainSummaryService` computes extent/AOI-bbox stats once via streaming `block_windows(1)` (or `512×512` chunks) keeping transient buffers `< 32 MB`, guarded by `_summary_lock = threading.Lock()`.
  - Cached result is keyed by `(elevation_sha256, slope_sha256, scope_key)` and invalidated on `RasterStore.reload()` or if `RasterStore` leaves `READY`.
- **Production Memory Design Target (To Be Verified in Phase 3C Implementation):**
  - Target RSS growth `< 120 MB` above Python/FastAPI baseline in **supported `rasterio` windowed mode** (`TERRAIN_ALLOW_PILLOW_FALLBACK=false`, `GDAL_CACHEMAX=32` MB) under the 20-concurrent-request benchmark defined in Section 9. This target is a design criterion to be measured and verified during Phase 3C implementation, not a pre-verified guarantee.

---

## 4. Terrain Service Architecture

All terrain logic will live under `backend/app/services/terrain/` as modular, testable services:

| Service Class | Responsibility | BHOOMI Reuse vs New |
|---|---|---|
| `RasterStore` | Fail-closed path resolution, SHA-256 lifecycle, lazy open, per-handle locks, windowed `rasterio` reads, CRS/NoData handling | **New** (replaces BHOOMI eager full-array `_PILRasterSource` in production) |
| `RasterMetadataService` | Exposes `selected_dir`, `failure_reason`, availability, backend mode, CRS, resolution, bounds, NoData, SHA-256 status | **New** |
| `ElevationService` | Point elevation lookup `(lat, lon) -> elev_m`, containing-pixel bounds & NoData checks | **Reused logic** from `TerrainQueryService.query_point` |
| `SlopeService` | Point slope lookup `(lat, lon) -> slope_deg`, steepness & slope-only HLZ candidate screening | **Reused logic** from `TerrainQueryService.query_point` |
| `TerrainSummaryService` | Streaming `raster_extent_stats` (or rectangular `aoi_bbox_stats`) + elevation/slope histograms with `_summary_lock` cache | **New** (streaming block-windowed aggregation) |
| `TerrainZoneService` | Serves `REGIONAL_ISOLATION_ZONES` (`zone_1_plains`..`zone_5_midhill_ridges`) under the consistent fallback policy | **New** (see Section 4.1 AOI/Zone boundary constraint) |
| `TransectService` | Haversine great-circle sampling between `start` and `end`, explicit NoData preservation (no forward-fill), relief, max slope, thalweg | **Modified** from `TerrainQueryService.sample_transect` (removes silent forward-fill/`0.0` substitution) |
| `NineSectorIsolationService` | Spatial-order 3×3 grid (`NW..SE`), 5th-percentile thalweg, `p10_e`, `delta_h`, `steep_pct`, `slope_based_hlz_candidate_pct`, independent `rank`, exact BHOOMI classification rules | **Modified** from `TerrainQueryService.compute_local_isolation_sequence` (preserves spatial order & empty sectors) |

### 4.1 AOI Presets vs Regional Terrain Zones & Coordinate Ordering
Inspection of `VARSHA-DEMO/src/data/settlements.ts` and `VARSHA-DEMO/src/data/terrain.ts` confirms:

1. **Four AOI Presets (`AOI_PRESETS` in `src/data/settlements.ts`):**
   All coordinate pairs in `AOI_PRESETS` (`bounds` and `center`) and `TRANSECT_PRESETS` (`start` and `end`) use **`[latitude, longitude]`** (`[[south_lat, west_lon], [north_lat, east_lon]]`):
   - `teesta_full`: *Teesta River Corridor — Full Basin* (`[[26.35, 88.25], [27.65, 88.85]]`)
   - `teesta_upper`: *Upper Teesta Valley (Mangan / Chungthang)* (`[[27.32, 88.42], [27.65, 88.78]]`)
   - `teesta_middle`: *Middle Teesta Gorge (Singtam / Rangpo / Sevoke)* (`[[26.82, 88.35], [27.35, 88.68]]`)
   - `teesta_lower`: *Lower Teesta Plains (Siliguri / Jalpaiguri)* (`[[26.40, 88.30], [26.86, 88.85]]`)

   **Axis-Order Conversion Rule:** At the API/storage boundary, `[lat, lon]` pairs are explicitly unpacked as `(lat, lon)` and passed to `rasterio` in **`(lon, lat)` / `(x, y)`** order (`dataset.index(lon, lat)`, `rasterio.windows.from_bounds(west_lon, south_lat, east_lon, north_lat, transform)`). Because Teesta latitudes (`26.1..28.1`) and longitudes (`87.7..89.1`) are disjoint, axis-reversal bugs are immediately caught by `validate_coordinates(lat, lon)` (`400 OUT_OF_BOUNDS`).

2. **Five Regional Terrain Zones (`REGIONAL_ISOLATION_ZONES` in `src/data/terrain.ts`):**
   - `zone_1_plains` (rank 1, `aoi: "teesta_lower"`): *Zone 1 — Lower Teesta Floodplains (Jalpaiguri / Haldibari)* (`1903.81 km²`)
   - `zone_2_foothill_fan` (rank 2, `aoi: "teesta_lower"`): *Zone 2 — Terai Foothill Fan & Gorge Mouth (Sevoke / Bagrakote)* (`620.4 km²`)
   - `zone_3_valley_bottlenecks` (rank 3, `aoi: "teesta_middle"`): *Zone 3 — Confined River-Valley Bottlenecks (Teesta Bazar / Rangpo / Singtam)* (`485.2 km²`)
   - `zone_4_alpine_valleys` (rank 4, `aoi: "teesta_upper"`): *Zone 4 — High Himalayan Alpine Valleys (Mangan / Chungthang)* (`1120.7 km²`)
   - `zone_5_midhill_ridges` (rank 5, `aoi: "teesta_middle"`): *Zone 5 — Broad Mid-Hill Ridges & Elevated Cores (Kalimpong / Gangtok)* (`312.9 km²`)

   **Boundary Gap & Rule:** `REGIONAL_ISOLATION_ZONES` are thematic geomorphic sub-regions without polygon or bounding-box definitions in `VARSHA-DEMO` or BHOOMI. Raster zonal statistics **cannot yet be computed** for `REGIONAL_ISOLATION_ZONES` without an approved boundary definition; `/api/v1/terrain/zones` therefore follows Section 5.0.

### 4.2 HLZ Terminology & Screening Limitations
Point-level and summary HLZ indicators must be named as slope-only screening indicators (`slope_based_hlz_candidate` / `slope_based_hlz_candidate_pct`), **not** `hlz_suitable` or an operational HLZ clearance. A slope threshold (`< 3.0°` with `elev > 150.0 m` in BHOOMI) does **not** evaluate surface condition, obstructions, approach/departure clearance, wind, landing dimensions, or operational/military safety constraints.

### 4.3 Settlement ID-to-Coordinate Resolution (Phase 3B Schema)
Verified against `backend/app/models/settlement.py`, `backend/app/repositories/settlement_repository.py`, and `backend/app/services/settlement_service.py`:
- `SettlementRepository(db).get_by_id(settlement_id)` looks up `SettlementModel` by primary key `id: String(64)` in SQLite and reads `row.lat` (`Float`) and `row.lon` (`Float`).
- **Missing / Invalid / OOB Handling:**
  - `row is None` -> `404 Not Found` (`code: "SETTLEMENT_NOT_FOUND"`).
  - Non-finite `row.lat`/`row.lon` or outside `[87.7, 89.1) x (26.1, 28.1)` -> `400 Bad Request` (`code: "OUT_OF_BOUNDS"`).
- **Strict Provenance Separation:** Only `row.lat` and `row.lon` are read to center the raster query; `row.elevation_m`, `row.slope_deg`, and `row.local_thalweg_m` are **never** used as `RASTER_DERIVED` inputs.
- **Demo Fallback Eligibility:** When `TERRAIN_PREFER_DEMO_FALLBACK=true` and rasters are unavailable, `DEMO_SEEDED` is eligible **only** for `settlement_id in {"singtam", "jalpaiguri"}` (the only keys in `NINE_SECTORS_BY_SETTLEMENT`); all other `settlement_id`s or `(lat, lon)` queries return `503 UNAVAILABLE`.

---

## 5. API Contract (`/api/v1/terrain/*`)

### 5.0 Uniform Fallback & Response Contract (Applies to All 6 Endpoints)
Every `/api/v1/terrain/*` endpoint obeys one identical HTTP & mutually exclusive provenance contract:
1. **`200 OK`, `data_source: "RASTER_DERIVED"`:** Returned **only** when `RasterStore` is `READY` (verified `teesta_elevation.tif` + `slope.tif`) AND the endpoint's spatial geometry is defined.
2. **`200 OK`, `data_source: "DEMO_SEEDED"`:** Returned **only** when `RASTER_DERIVED` is unavailable (or lacks approved zone boundaries for `/zones`) **AND** `TERRAIN_PREFER_DEMO_FALLBACK=true` **AND** a matching seeded dataset exists (`BHOOMI_CORRIDOR_STATS` for `/summary` without `aoi` or `aoi="teesta_full"`, `REGIONAL_ISOLATION_ZONES` for `/zones`, `TRANSECT_PRESETS` for `/transect?preset_id=...`, `NINE_SECTORS_BY_SETTLEMENT` for `singtam`/`jalpaiguri` on `/isolation-9sector`).
3. **`503 Service Unavailable`, `data_source: "UNAVAILABLE"`:** Returned in **all** other cases when verified raster data or eligible fallback is unavailable.
4. **Optional Separate Status Endpoint:** If health/diagnostics need a non-failing `200 OK` probe when rasters are absent, expose a separate `GET /api/v1/terrain/status` endpoint returning `raster_status` rather than altering `/summary`'s `503` contract.
5. **No Silent Mixing:** A response never mixes `RASTER_DERIVED` and `DEMO_SEEDED` values.

### 5.1 `GET /api/v1/terrain/summary`
- **Query Params:** `aoi: Optional[Literal["teesta_full", "teesta_upper", "teesta_middle", "teesta_lower"]] = None`
- **`RASTER_DERIVED` (`200 OK`):** Computes `raster_extent_stats` (`stats_scope: "RASTER_EXTENT_RECTANGLE"`) or `aoi_bbox_stats` (`"AOI_VIEWPORT_BBOX"`): `total_pixels`, `valid_pixels`, `nodata_pixels`, `min_elevation_m`, `max_elevation_m`, `mean_elevation_m`, `mean_slope_deg`, `max_slope_deg`, `steep_area_pct` (`slope >= 25.0°`), `slope_based_hlz_candidate_pct` (`elev > 150.0m & slope < 3.0°`), 4-bin `elevation_distribution` and `slope_distribution`, and `basin_area_sq_km: null` (never `28627.61`).
- **`DEMO_SEEDED` (`200 OK`):** Only for `aoi is None` or `aoi == "teesta_full"`, returning `BHOOMI_CORRIDOR_STATS`.
- **Unavailable:** `503 Service Unavailable` with `{ data_source: "UNAVAILABLE", detail: ... }`.

### 5.2 `GET /api/v1/terrain/elevation`
- **Query Params:** `lat: float` (`-90..90`), `lon: float` (`-180..180`)
- **Response (`200 OK`, `RASTER_DERIVED`):** `{ lat, lon, elevation_m: float | null, is_nodata: bool, in_bounds: bool, row: int, col: int, data_source: "RASTER_DERIVED" }` (`elevation_m` is `null` when `is_nodata=true`; never `0.0`).
- **Errors:** `400 OUT_OF_BOUNDS`, `422`, `503 UNAVAILABLE`.

### 5.3 `GET /api/v1/terrain/slope`
- **Query Params:** `lat: float`, `lon: float`
- **Response (`200 OK`, `RASTER_DERIVED`):** `{ lat, lon, slope_deg: float | null, steep_hazard: bool | null, slope_based_hlz_candidate: bool | null, is_nodata: bool, in_bounds: bool, row: int, col: int, data_source: "RASTER_DERIVED" }`.
  - When `slope_deg` is NoData: `slope_deg = null`, `steep_hazard = null`, `is_nodata = true`.
  - When **either** elevation or slope at `(row, col)` is NoData: `slope_based_hlz_candidate = null`. Never substitute `0.0`.
- **Errors:** `400 OUT_OF_BOUNDS`, `422`, `503 UNAVAILABLE`.

### 5.4 `GET /api/v1/terrain/zones`
- **Query Params:** `aoi: Optional[Literal["teesta_full", "teesta_upper", "teesta_middle", "teesta_lower"]]`
- **Response (`200 OK` when `TERRAIN_PREFER_DEMO_FALLBACK=true`):** `data_source: "DEMO_SEEDED"`, `boundary_status: "UNAVAILABLE_NO_APPROVED_POLYGONS"`, `zones: list[TerrainZoneOut]`.
- **Errors:** `422`, `503 UNAVAILABLE` (default).

### 5.5 `GET /api/v1/terrain/isolation-9sector`
- **Query Params:** Either `settlement_id: str` OR (`lat: float` AND `lon: float`), plus `radius_km: float = 5.0` (`0.5 <= radius_km <= 10.0`).
- **Response (`200 OK`):**
  - `data_source: "RASTER_DERIVED" | "DEMO_SEEDED"`
  - `center_lat: float`, `center_lon: float`, `radius_km: float`, `local_thalweg_m: float`, `valid_sector_count: int`
  - `sectors: list[NineSectorCellOut]` — **always 9 items in fixed spatial order `["NW", "N", "NE", "W", "C", "E", "SW", "S", "SE"]`**.
  - Each sector carries: `code`, `name`, `is_valid: bool`, `valid_pixels: int`, `rank: int | null`, `stage: str | null`, `mean_elev_m: float | null`, `p10_elev_m: float | null`, `mean_slope_deg: float | null`, `steep_area_pct: float | null` (`0–100`), `slope_based_hlz_candidate_pct: float | null` (`0–100`), `delta_thalweg_m: float | null`, `critical_rise_display: str | null`, `score: float | null`, `prediction: Literal["ISOLATED_LIKELY", "TERRAIN_SAFE"] | null`, `mechanism: str | null`.
- **Errors:** `400`, `404` (`SETTLEMENT_NOT_FOUND`), `422`, `503 UNAVAILABLE`.

### 5.6 `GET /api/v1/terrain/transect`
- **Query Params:** `preset_id: Optional[Literal["sevoke_gorge", "teesta_bazar_valley", "jalpaiguri_floodplain"]]` OR (`start_lat`, `start_lon`, `end_lat`, `end_lon`), plus `samples: int = 60` (`10 <= samples <= 500`).
- **Transect NoData & Minimum Valid-Sample Rules:**
  - Unlike BHOOMI's `sample_transect` (which silently forward-fills from `elev_list[-1]` or substitutes `0.0`), VARSHA **never** forward-fills, interpolates, or substitutes `0.0` for missing terrain values.
  - Each returned point carries `is_nodata: bool`, which is `true` whenever **either** the elevation sample or the slope sample is NoData/non-finite.
  - Each measurement is preserved independently: `elevation_m: float | null` is `null` **only** when elevation is NoData, and `slope_deg: float | null` is `null` **only** when slope is NoData.
  - A sample is a **valid paired sample** only when **both** `elevation_m` and `slope_deg` are non-null/valid (`is_nodata == false`).
  - `thalweg_m`, `relief_m`, and `max_slope_deg` are computed strictly over **valid paired samples** (`thalweg_m = min(valid_paired_elevs)`, `relief_m = max(valid_paired_elevs) - min(valid_paired_elevs)`, `max_slope_deg = max(valid_paired_slopes)`).
  - **Minimum Valid Samples:** At least `2` valid paired samples are required; if `< 2` valid paired samples exist, return `422 Unprocessable Entity` (`code: "INSUFFICIENT_VALID_SAMPLES"`).
- **Errors:** `400`, `404`, `422`, `503 UNAVAILABLE`.

---

## 6. Data Provenance & Pixel Indexing Policy

1. **Authoritative NoData Policy:** Read `dataset.nodata` from GeoTIFF header (`-32767.0` in both rasters, overriding BHOOMI `config.py`'s stale `-32768.0`), masking any value `<= -32767.0` or non-finite (`NaN`/`Inf`).
2. **Containing-Pixel Indexing & Boundary Behavior:**
   - Default sampling is **containing-pixel sampling** via `dataset.index(lon, lat)` (`rasterio.transform.rowcol(transform, lon, lat, op=math.floor)`), **not** nearest-pixel-center (`round`).
   - Top/left edges (`lat == 28.1`, `lon == 87.7` -> `(0, 0)`) are in-bounds; bottom/right edges (`lat == 26.1` -> `row = 5040`, `lon == 89.1` -> `col = 7200`) are out-of-bounds. Valid domain is `[87.7, 89.1) x (26.1, 28.1]`, enforced by `0 <= row < height and 0 <= col < width` (`400 OUT_OF_BOUNDS` otherwise).
3. **Seeded Settlement Preservation:** `/api/v1/settlements` continues returning Phase 3B seeded DB values (`DEMO_SEEDED`), separate from `/api/v1/terrain/*` (`RASTER_DERIVED`).

---

## 7. Nine-Sector Formula, Units & Exact BHOOMI Classification Rules

Verified directly against `Bhoomi/src/api/terrain_service.py` (`compute_local_isolation_sequence`, lines 419–605):
1. **Window & Radius Semantics:** `radius_km` defaults to `5.0` (`10 km × 10 km` window), `d_lat = radius_km / 111.139`, `d_lon = radius_km / (111.139 * cos(radians(lat)))`, clamped to `TEESTA_BBOX`.
2. **Thalweg:** `local_thalweg` = `5th percentile` of valid DEM pixels in the overall window.
3. **Units & Exact Formula:**
   - `steep_area_pct` = `np.mean(svals >= 25.0) * 100.0` (`0–100`% scale, slope `>= 25.0°`).
   - `slope_based_hlz_candidate_pct` = `np.mean((evals > 150.0) & (svals < 3.0)) * 100.0` (`0–100`% scale).
   - `delta_thalweg_m` = `max(0.2, p10_elev_m - local_thalweg)` in meters.
   - `score` = `delta_thalweg_m - (steep_area_pct * 0.2)` (smaller = isolates earlier).
4. **Exact BHOOMI Classification Thresholds (`stage`, `prediction`, `critical_rise_display`, `mechanism`) — `terrain_service.py` lines 515–605:**
   - `STAGES` mapped by `(rank - 1)` for `rank = 1..9`: `["1st — Earliest", "2nd — Early", "3rd — High", "4th — Moderate-High", "5th — Intermediate", "6th — Moderate-Low", "7th — Conditional", "8th — Safe Buffer", "9th — Safest Refuge"]`.
   - **Branch 1 (`if steep_area_pct >= 35.0`):**
     - `critical_rise_display = "Slope Cutoff Risk"`, `prediction = "ISOLATED_LIKELY"` (normalized from BHOOMI `"ISOLATED LIKELY"`).
     - `mechanism = f"Precipitous canyon flank ({steep_area_pct:.1f}% slopes ≥ 25°, mean {mean_slope_deg:.1f}°) — acute rockfall, debris chute, and roadway severance vulnerability."`
   - **Branch 2 (`elif delta_thalweg_m <= 4.0 and mean_elev_m < 250.0`):**
     - `critical_rise_display = f"+{round(delta_thalweg_m, 1):.1f}m"`, `prediction = "ISOLATED_LIKELY"`.
     - `mechanism = f"Low-lying alluvial corridor (mean {mean_elev_m:.0f}m, slope {mean_slope_deg:.1f}°) within +{delta_thalweg_m:.1f}m of thalweg — early planar submergence and lateral channel inundation risk."`
   - **Branch 3 (`elif delta_thalweg_m <= 10.0`):**
     - `critical_rise_display = f"+{round(delta_thalweg_m, 1):.1f}m"`, `prediction = "ISOLATED_LIKELY"`.
     - `mechanism = f"Confined river terrace (+{delta_thalweg_m:.1f}m above thalweg, slope {mean_slope_deg:.1f}°) — compromised during moderate surge levels with bottleneck flooding."`
   - **Branch 4 (`elif slope_based_hlz_candidate_pct >= 10.0 or (mean_slope_deg < 5.0 and delta_thalweg_m > 15.0)`):**
     - `critical_rise_display = f"+{round(delta_thalweg_m, 1):.1f}m"`, `prediction = "TERRAIN_SAFE"` (normalized from BHOOMI `"TERRAIN SAFE"`).
     - `mechanism = f"Elevated flat terrace/plateau ({slope_based_hlz_candidate_pct:.1f}% slope-based HLZ candidate ground, mean {mean_elev_m:.0f}m) — stable emergency refuge platform positioned safely above river surge."` (BHOOMI source text uses `"HLZ ground"`, qualified here per Section 4.2).
   - **Branch 5 (`else`):**
     - `critical_rise_display = f"+{round(delta_thalweg_m, 1):.1f}m"`, `prediction = "TERRAIN_SAFE" if delta_thalweg_m > 15.0 else "ISOLATED_LIKELY"`.
     - `mechanism = f"Upland terrain (mean {mean_elev_m:.0f}m, +{delta_thalweg_m:.1f}m above thalweg) — topographically elevated buffer zone with low direct inundation exposure."`
5. **Spatial Ordering & Empty-Sector Handling:** Output `sectors` array is **always** in spatial order `NW, N, NE, W, C, E, SW, S, SE`. Valid sectors are ranked independently by `(score, delta_thalweg_m, code)` ascending. Empty sectors (`valid_pixels == 0`) return `is_valid: false`, `valid_pixels: 0`, `rank: null`, `stage: null`, `prediction: null`, `critical_rise_display: null`, `mechanism: null`, and `null` for all numeric metrics.
6. **Physical Limitation:** Static topographic screening heuristic only — **not** a hydrodynamic flood-routing, dam-break, or rainfall-runoff model.

---

## 8. Compatibility Strategy (`rasterio` Production Backend vs Legacy Pillow Mode)

1. **Supported Production Backend (`rasterio`):** Sole production backend, using windowed GeoTIFF reads (`GDAL_CACHEMAX=32` MB) and `dataset.index(lon, lat)`.
2. **Legacy Diagnostic Mode (`_PILRasterSource`):** **Disabled by default** (`TERRAIN_ALLOW_PILLOW_FALLBACK=False`). Loads `~290.30 MB` combined full arrays into RAM and is excluded from the `< 120 MB` RSS design target.
3. **Python 3.14.5 Windows Runtime:** Synchronous FastAPI handlers and `BypassSandbox: true` for `pytest` / network-socket test clients.

---

## 9. Testing & Acceptance Criteria

All Phase 3C tests must run against an **isolated temporary SQLite DB** (`tmp_path`), never modifying `backend/data/varsha.db`, `BHOOMI`, or `JATAYU-AI`.

| Test Category | Scope & Assertions |
|---|---|
| **Unit — Fail-Closed Storage & Checksum** | `TERRAIN_DATA_DIR` unset -> checks `backend/data/raster/`; `TERRAIN_DATA_DIR` set to invalid/mismatched dir -> fails closed to `UNAVAILABLE` (never falls back to bundled); SHA-256 pass/fail. |
| **Unit — Known Coordinates & Point NoData** | Containing-pixel `dataset.index(lon, lat)` (`op=math.floor`) against Stage 1 reference files with float tolerance (`abs <= 0.05` / `1e-2` for rounded display):<br>- `Singtam`: `(27.2340, 88.5010)` -> `(row 3117, col 2883)`, elevation `419.0 m`, slope `26.28°`<br>- `Teesta Bazar`: `(27.0650, 88.4280)` -> `(row 3726, col 2620)`, elevation `279.0 m`, slope `21.77°`<br>- `Siliguri`: `(26.7271, 88.3953)` -> `(row 4942, col 2503)`, elevation `125.0 m`, slope `0.81°`<br>- `Gangtok`: `(27.3314, 88.6138)` -> `(row 2766, col 3289)`, elevation `1648.0 m`, slope `10.00°`<br>Point NoData returns `is_nodata=True`, `elevation_m=None` / `slope_deg=None`, `slope_based_hlz_candidate=None` if either is NoData. |
| **Unit — Axis-Reversal & Edge Bounds** | Swapped `(lon, lat)` -> `400 OUT_OF_BOUNDS`; `(28.1, 87.7)` -> `(0, 0)` in-bounds; `(26.1, 87.7)` and `(28.1, 89.1)` -> `400 OUT_OF_BOUNDS`. |
| **Unit — Transect NoData & Budget** | `is_nodata=True` when either elevation or slope is NoData; independent null preservation (`elevation_m=None` only when elev NoData, `slope_deg=None` only when slope NoData; no forward-fill/`0.0`); `thalweg_m`/`relief_m`/`max_slope_deg` computed over valid paired samples only; `< 2` valid paired samples -> `422 INSUFFICIENT_VALID_SAMPLES`; > `8 MB` combined window falls back to `1×1` reads. |
| **Unit — 9-Sector Spatial Order, Formula & Settlement Lookup** | `sectors` order always `NW..SE`; `rank` independent; all 5 exact BHOOMI `prediction`/`critical_rise_display`/`mechanism` branches; empty sector -> `is_valid=False, rank=None, stage=None, prediction=None, critical_rise_display=None, mechanism=None`; `settlement_id` lookup reads only `lat/lon` (`404` if missing, `400` if OOB). |
| **Uniform `503` Fallback Policy** | All 6 endpoints return `503 UNAVAILABLE` when rasters absent & `TERRAIN_PREFER_DEMO_FALLBACK=false`, and `DEMO_SEEDED` only where defined when `true`. |
| **API Integration** | All 6 `/api/v1/terrain/*` endpoints via `TestClient` (`200, 400, 404, 422, 503`). |
| **Memory & Concurrency Benchmark** | In **supported `rasterio` windowed mode** (`TERRAIN_ALLOW_PILLOW_FALLBACK=false`, `GDAL_CACHEMAX=32` MB), `ThreadPoolExecutor(max_workers=8)` running 20 mixed requests (8 `/elevation`, 4 `/slope`, 4 `/isolation-9sector`, 4 `/transect` including diagonal) verifying `psutil` RSS delta `< 120 MB` and zero thread errors. |
| **Phase 3B Regression** | Re-run all 6 existing `backend/tests/test_backend.py` tests and verify `6/6` pass unchanged. |

---

## 10. Dependency-Aware Implementation Sequence (Future Phase 3C)

1. **Implementation Stage 1 (Storage & Config):** `backend/app/core/config.py`, `backend/app/services/terrain/raster_store.py`, `backend/.env.example`.
2. **Implementation Stage 2 (Services & Schemas):** `backend/app/schemas/terrain.py`, `backend/app/services/terrain/{metadata,elevation,slope,summary,zones,transect,isolation}.py`.
3. **Implementation Stage 3 (API Router):** `backend/app/api/v1/endpoints/terrain.py`, `backend/app/api/v1/router.py`.
4. **Implementation Stage 4 (Verification & Report):** `backend/tests/test_terrain.py`, `docs/PHASE_3C_BACKEND_REPORT.md`.

---

## 11. Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Full-array load (`290.30 MB`) or unbounded GDAL cache | High | `rasterio` windowed reads (`8 MB` combined cap + `BoundedSemaphore(4)`), `GDAL_CACHEMAX=32` MB, Pillow disabled by default. |
| GDAL/rasterio thread-safety crash | High | Per-handle `threading.Lock()` around `.index()` and `.read()`. |
| Misrepresenting raster rectangle as Teesta basin | Medium | Name full stats `raster_extent_stats`, omit `totalAreaSqKm` in `RASTER_DERIVED`, require approved polygons for basin stats. |
| Missing polygons for `REGIONAL_ISOLATION_ZONES` | Medium | Never invent polygons; `/zones` returns `DEMO_SEEDED` (if enabled) or `503 UNAVAILABLE`. |
| Invalid `TERRAIN_DATA_DIR` silently falling back to bundled | Medium | Fail closed to `UNAVAILABLE` with `selected_dir` and `failure_reason` recorded. |

---

## 12. Stage 2 Audit Corrections

1. **Known-Coordinate Test Reconciliation:** Reconciled test coordinates with Stage 1 and `src/data/settlements.ts` (`singtam (27.2340, 88.5010)`, `teesta_bazar (27.0650, 88.4280)`, `siliguri (26.7271, 88.3953)`, `gangtok (27.3314, 88.6138)`).
2. **Pixel Indexing Correction:** Defined containing-pixel sampling (`dataset.index(lon, lat)` / `op=math.floor`) as default, with half-open bounds `[87.7, 89.1) x (26.1, 28.1]`.
3. **Pillow Fallback Policy:** Made `rasterio` the sole supported production backend, disabled `_PILRasterSource` by default (`TERRAIN_ALLOW_PILLOW_FALLBACK=False`), and scoped `< 120 MB` RSS target strictly to `rasterio` windowed mode.
4. **AOI vs Terrain-Zone Mapping:** Documented exact `AOI_PRESETS` (4) and `REGIONAL_ISOLATION_ZONES` (5), noting raster zonal stats cannot be computed for zones without approved polygons.
5. **Consistent Fallback Policy:** Established uniform `RASTER_DERIVED` / `DEMO_SEEDED` / `UNAVAILABLE` rules without silent mixing.

---

## 13. Stage 2 Final Audit Corrections

1. **Complete Summary API Contract (Section 5.1):** Reconciled `/summary` with `BHOOMI_CORRIDOR_STATS` (optional `aoi`, streaming 4-bin histograms, `valid_pixels`/`nodata_pixels`, no `totalAreaSqKm: 28627.61` in `RASTER_DERIVED`).
2. **Raster Extent vs Teesta Corridor (Section 5.1 & Section 11):** Named full-dataset stats `raster_extent_stats` and AOI-bbox stats `aoi_bbox_stats`.
3. **Nine-Sector Spatial Ordering (Section 5.5 & Section 7.5):** Fixed `sectors` array order to `NW..SE` with independent `rank`.
4. **Nine-Sector Formula & Empty-Sector Verification (Section 7):** Verified `steep_area_pct` (`>= 25.0°`, `0–100`), `max(0.2, ...)`, `radius_km = 5.0` (`111.139` km/deg), and `is_valid: false, rank: null` empty-sector handling.
5. **Uniform `503` Unavailable Contract (Section 5.0):** All six endpoints return `503 UNAVAILABLE` when unavailable.
6. **Fail-Closed Invalid Explicit Directory (Section 2.1):** Invalid explicit `TERRAIN_DATA_DIR` fails closed to `UNAVAILABLE`.
7. **HLZ Screening Terminology (Section 4.2 & Section 5.3):** Renamed to `slope_based_hlz_candidate` / `slope_based_hlz_candidate_pct` with unassessed operational constraints documented.
8. **AOI Coordinate Ordering (Section 4.1 & Section 9):** Documented `[lat, lon]` frontend order, `(lon, lat)` `rasterio` conversion, and axis-reversal tests.

---

## 14. Revised Readiness Decision

Superseded by Section 16 below following the Final Technical Audit.

---

## 15. Final Technical Audit Corrections

1. **Rasterio `1×1` Read Semantics (Section 2.2 & Section 3.1):** Corrected the `4 bytes` I/O oversimplification — both GeoTIFFs are tiled (`256×256`, LZW-compressed), so a `1×1` window returns `4 bytes` of NumPy payload while GDAL decodes `256 KiB` tiles into the GDAL block cache (`GDAL_CACHEMAX=32` MB).
2. **Transect Memory Budget & Concurrency (Section 3.2 & Section 9):** Clarified the window cap as `8 MB` combined across both rasters (`4 MB` per raster), gated multi-pixel windows `> 1 MB` with `BoundedSemaphore(4)`, defined the exact 20-request `ThreadPoolExecutor` benchmark workload, and framed `< 120 MB` RSS as a design target to be measured during Phase 3C implementation.
3. **Transect NoData Behavior (Section 4 & Section 5.6):** Inspected BHOOMI's `sample_transect` (which silently forward-fills or substitutes `0.0`); replaced with explicit `is_nodata: bool` and `null` values per point, summary metrics computed over valid samples only, and `422 INSUFFICIENT_VALID_SAMPLES` when `< 2` valid paired samples exist.
4. **Nine-Sector Classification Fields & Exact `mechanism` Templates (Section 5.5 & Section 7.4):** Inspected BHOOMI's exact `STAGES`, `prediction` (`ISOLATED_LIKELY` / `TERRAIN_SAFE`), `critical_rise_display`, and all 5 `mechanism` template branches (`terrain_service.py` lines 515–605), and defined all classification fields (including `mechanism`) as `null` for empty sectors (`is_valid: false`).
5. **Point-Query NoData Schemas (Section 5.2 & Section 5.3):** Made `elevation_m`, `slope_deg`, `steep_hazard`, and `slope_based_hlz_candidate` explicitly nullable (`null` on NoData, with `slope_based_hlz_candidate = null` if *either* elevation or slope is NoData; never `0.0`).
6. **Settlement ID-to-Coordinate Resolution (Section 4.3 & Section 5.5):** Documented Phase 3B `SettlementRepository.get_by_id` lookup reading only `lat/lon` (`404` missing, `400` OOB), never using seeded `elevation_m`/`slope_deg` as raster inputs, and preserving `DEMO_SEEDED` eligibility strictly for `singtam` and `jalpaiguri`.

---

## 16. Final Readiness Recommendation

**`CONDITIONAL READY FOR PHASE 3C IMPLEMENTATION`**

This document remains a planning blueprint, not an implementation authorization. Implementation must not begin until this final technical revision is reviewed and explicitly authorized by the user.
