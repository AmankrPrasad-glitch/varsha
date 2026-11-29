# VARSHA — PHASE 3C, STAGE 1: READ-ONLY TERRAIN DATA & ALGORITHM DISCOVERY REPORT

**Project Root:** `E:\project\VARSHA\VARSHA-DEMO`  
**Reference Projects:**
- **BHOOMI:** `E:\project\VARSHA\Bhoomi zip\Bhoomi`
- **JATAYU-AI:** `E:\project\VARSHA\JATAYU-AI\JATAYU-AI`  
**Date:** 2026-11-29  
**Mode:** Strictly Read-Only Discovery (No code, rasters, or dependencies modified)

---

## 1. Executive Summary

- **VARSHA-DEMO (`E:\project\VARSHA\VARSHA-DEMO`)** currently contains **zero** local raster or vector GIS files (`.tif`, `.geojson`, `.shp`, etc.) and relies entirely on hardcoded TypeScript terrain summaries and presets in `src/data/terrain.ts` and `src/data/settlements.ts`.
- **BHOOMI (`E:\project\VARSHA\Bhoomi zip\Bhoomi`)** contains **16 GeoTIFFs** (9 unique 1-arc-second USGS/NASA SRTM v3 tiles + 3 duplicate raw tiles + 4 processed/output rasters) plus `sim_cache.npz`. Its authoritative `data/output/teesta_elevation.tif` and `data/output/slope.tif` (`5040×7200`, `EPSG:4326`, ~30.8m resolution) cover **100% of VARSHA's 11 settlements** with valid, non-NoData pixels.
- **JATAYU-AI** provides complementary vector-topology (`NetworkX` + `PyProj.Geod` + Tobler slope-impedance routing in `gis_engine.py` / `isolation_engine.py`), while its 90m Copernicus DEM download (`terrain_engine.py`) is redundant and network-brittle compared to BHOOMI's local 30m SRTM deliverables.
- **Readiness Decision:** **READY FOR PHASE 3C IMPLEMENTATION PLANNING**

---

## 2. VARSHA-DEMO Raster & Geospatial Inventory

Recursive scan of `E:\project\VARSHA\VARSHA-DEMO` (excluding `node_modules/`) for `.tif`, `.tiff`, `.vrt`, `.img`, `.asc`, `.dem`, `.gpkg`, `.shp`, `.geojson`, `.mbtiles`:
- **Discovered Files:** `[]` (**0** raster or vector files).
- **Terrain-Related Directories:** None (`backend/data/` contains only `varsha.db` SQLite database).

---

## 3. BHOOMI Data Provenance & Integrity

- **Source & Provenance (`Bhoomi/outputs/reports/data_sources.md`):**
  - **Dataset:** NASA / USGS Shuttle Radar Topography Mission (SRTM) Version 3.0 (`SRTMGL1`), 1 arc-second global C-band InSAR.
  - **Horizontal / Vertical Datum:** `EPSG:4326` (WGS 84) / `EGM96` geoid (orthometric height in metres).
  - **Resolution Verification:** `0.0002777777777777778°` (`1/3600°`) = **~30.8m** nominal ground spacing at `27°N`, matching the documented 30m specification.
  - **Tile Provenance:** 9 unique 1°×1° tiles (`n26_e087` through `n28_e089`) in `data/raw/srtm/downloaded_tiles/`, plus 3 browser-download duplicates (`n26_e088_1arc_v3 (1).tif`, `(2).tif`, `n26_e089_1arc_v3 (1).tif`) skipped by `inspect_tiles.py`.
  - **License / Attribution:** NASA Earth Science Data Systems / USGS Public Domain (SRTMGL1 v3).

### Authoritative File SHA-256 Checksums
| Artifact | Path (relative to BHOOMI) | Size (Bytes / MB) | SHA-256 Checksum |
|---|---|---|---|
| **Elevation DEM** | `data/output/teesta_elevation.tif` | `30,010,057` (`28.62 MB`) | `3dec0e0aeaa8646fe48606fa0388935e3d38201d3b871c8534ff7b7802f1a5a0` |
| **Metric Slope (WGS84)** | `data/output/slope.tif` | `148,366,103` (`141.49 MB`) | `26cd93f87616c34060f079dbe6cc6058bc66e218b76b0fc28c5b4737fa4f2b36` |
| **Metric Slope (UTM 45N)** | `data/processed/slope_utm45n.tif` | `143,711,242` (`137.05 MB`) | `a82cd15c5da5066a22b95ff72ada93eeddccc8d91d90ea4e6e60b3a8c596cf9b` |
| **Downsampled Sim Cache** | `data/processed/sim_cache.npz` | `1,054,639` (`1.01 MB`) | `142edd67b225b78459de37340f134575cabaedce54aa4f6a3f6486f0a2de9f0b` |

---

## 4. Raster Metadata Tables (Observed via `rasterio`)

| File | Dimensions | Bands | CRS | Pixel Resolution | NoData | DType | Bounds `(W, S, E, N)` | Classification |
|---|---|---|---|---|---|---|---|---|
| `data/output/teesta_elevation.tif` | `5040×7200` | `1` | `EPSG:4326` | `(0.00027778°, 0.00027778°)` | `-32767.0` | `float32` | `(87.7, 26.1, 89.1, 28.1)` | **Derived (Authoritative Mosaic)** |
| `data/output/slope.tif` | `5040×7200` | `1` | `EPSG:4326` | `(0.00027778°, 0.00027778°)` | `-32767.0` | `float32` | `(87.7, 26.1, 89.1, 28.1)` | **Derived (Horn Slope)** |
| `data/processed/slope_utm45n.tif` | `4709×7438` | `1` | `EPSG:32645` | `(30.0m, 30.0m)` | `-32767.0` | `float32` | `(568763.08, 2886921.31, 710033.08, 3110061.31)` | **Derived (Intermediate UTM)** |
| `data/processed/teesta_elevation.tif` | `5040×7200` | `1` | `EPSG:4326` | `(0.00027778°, 0.00027778°)` | `-32767.0` | `float32` | `(87.7, 26.1, 89.1, 28.1)` | **Derived (Duplicate Copy)** |
| `data/raw/srtm/downloaded_tiles/*.tif` (12) | `3601×3601` | `1` | `EPSG:4326` | `(0.00027778°, 0.00027778°)` | `-32767.0` | `int16` | 1°×1° tiles (`87°E–90°E`, `26°N–29°N`) | **Source Dataset (9 unique + 3 dups)** |

### Coverage & Pixel Comparison Against VARSHA's 11 Settlements
| Settlement | Lat / Lon | BHOOMI 30m Pixel (`elev` / `slope`) | VARSHA Demo (`elevationM` / `slopeDeg`) |
|---|---|---|---|
| `singtam` | `27.2340, 88.5010` | `419.0m` / `26.28°` | `358m` / `18.4°` |
| `rangpo` | `27.1770, 88.5320` | `341.0m` / `20.21°` | `318m` / `16.2°` |
| `teesta_bazar` | `27.0650, 88.4280` | `279.0m` / `21.77°` | `205m` / `24.8°` |
| `jalpaiguri` | `26.5400, 88.7200` | `89.0m` / `2.10°` | `84m` / `1.4°` |
| `sevoke` | `26.8830, 88.4720` | `233.0m` / `19.32°` | `178m` / `27.5°` |
| `mangan` | `27.5080, 88.5340` | `1061.0m` / `19.67°` | `956m` / `26.4°` |
| `chungthang` | `27.6040, 88.6450` | `1591.0m` / `8.53°` | `1790m` / `29.1°` |
| `bagrakote` | `26.8850, 88.5650` | `200.0m` / `1.18°` | `218m` / `3.8°` |
| `siliguri` | `26.7271, 88.3953` | `125.0m` / `0.81°` | `121m` / `1.9°` |
| `kalimpong` | `27.0594, 88.4695` | `1175.0m` / `17.42°` | `1248m` / `11.4°` |
| `gangtok` | `27.3314, 88.6138` | `1648.0m` / `10.00°` | `1648m` / `13.8°` |

---

## 5. BHOOMI Algorithm Findings

- **Elevation Extraction (`src/api/terrain_service.py`):** Preloads `teesta_elevation.tif` & `slope.tif` (`5040×7200` `float32`, ~180 MB RAM) for sub-millisecond indexing via `dem_src.index(lon, lat)`. Validates `TEESTA_BBOX` (`26.10°N–28.10°N`, `87.70°E–89.10°E`) and extracts `local_window_radius=8` (~500m) min/max/mean relief.
- **Metric Slope (`src/terrain_analysis/analyze_terrain.py`):** Reprojects `EPSG:4326` -> `EPSG:32645` (UTM 45N, `30.0m`), applies Horn's 3×3 8-neighbour `scipy.ndimage.convolve` kernels (`dz/dx`, `dz/dy`), erodes 1-pixel borders around NoData, and reprojects back to `EPSG:4326`.
- **Transect (`terrain_service.py:sample_transect`):** Computes spherical Haversine distance (`R=6371.0 km`), interpolates `10–500` equidistant points (`np.linspace`), and samples elevation/slope with forward-fill for isolated NoData pixels.
- **9-Sector Isolation (`terrain_service.py:compute_local_isolation_sequence`):** Extracts `±radius_km` (`1–20 km`) window, computes `local_thalweg` as the **5th percentile** of valid elevation, partitions into 3×3 sectors (`NW..SE`), evaluates `p10_valley_floor`, `delta_h`, `steep_pct >= 35.0`, `hlz_pct`, and ranks deterministically via `score = delta_h - (steep_pct * 0.2)`.
- **HAND Proxy (`src/visualization/sim_grid.py`):** Downsamples 10× to `504×720` (~308m) and computes `valley_diff = max(0, dem_down - minimum_filter(safe_dem, size=15))`.
- **Windows Portability & Stubs:** `_PILRasterSource` reads TIFF tags (`33550`, `33922`) via Pillow + `affine` if `rasterio` C-extensions are blocked. Note: `low_lying.py` and `slope.py` are unimplemented Phase 1 stubs; `config.py` uses `-32768.0` while rasters use `-32767.0`.

---

## 6. JATAYU-AI Complementary vs. Duplicate Findings

- **Complementary (Reusable):**
  - `gis_engine.py`: `PyProj.Geod(ellps="WGS84")` geodesic distance & `NetworkX` road topology.
  - `isolation_engine.py`: Tobler slope-impedance edge speed calculation (reducing travel speed by 3% per degree above 6°) and multimodal rail/HLZ routing.
  - `raster_engine.py`: GeoTIFF clipping, Lee speckle filtering, Otsu thresholding, and NDWI helpers.
- **Duplicate / Inferior for Teesta:**
  - `terrain_engine.py` downloads 90m Copernicus GLO-90 tiles from AWS S3 at runtime; BHOOMI's local 30m SRTM deliverables are 3× finer and offline-ready.

---

## 7. VARSHA Frontend Terrain Data Contract (`src/data/terrain.ts`, `src/types/index.ts`)

- **Summary (`BHOOMI_CORRIDOR_STATS`):** `totalAreaSqKm: 28627.61`, `resolutionM: 30`, `minElevationM: 31`, `maxElevationM: 8252`, `meanElevationM: 1917.4`, `meanSlopeDeg: 15.41`, `elevationDistribution` (4 bins), `slopeDistribution` (4 bins).
- **Regional Zones (`REGIONAL_ISOLATION_ZONES`):** 5 `TerrainZoneSummary` objects (`zone_1_plains`..`zone_5_midhill_ridges`) with `rank`, `stage`, `aoi`, `meanElevM`, `meanSlopeDeg`, `steepPct`, `lowLyingPct`, `hlzSafePct`, `prediction`.
- **Transect Presets (`TRANSECT_PRESETS`):** `sevoke_gorge`, `teesta_bazar_valley`, `jalpaiguri_floodplain` returning `TransectPreset` (`thalwegM`, `maxSlopeDeg`, `reliefM`, `points[]`).
- **9-Sector Inspector (`NINE_SECTORS_BY_SETTLEMENT`):** Currently hardcoded only for `singtam` and `jalpaiguri` (`NineSectorCell` with `code`, `rank`, `stage`, `meanElevM`, `p10ElevM`, `meanSlopeDeg`, `steepAreaPct`, `deltaThalwegM`, `criticalRiseDisplay`, `prediction`, `mechanism`).

---

## 8. Proposed Terrain Backend Contract (`/api/v1/terrain/*`)

| Method & Path | Request / Query | Response Schema | Real Raster vs. Fallback |
|---|---|---|---|
| `GET /api/v1/terrain/summary` | `aoi?: AOIId` | `CorridorStats` (`elevationDistribution`, `slopeDistribution`) | **Real raster-derived** (full corridor from BHOOMI TIFs; AOI-clipped if raster mounted, else labeled seeded fallback) |
| `GET /api/v1/terrain/elevation` | `lat: float, lon: float` | `{ lat, lon, elevation_m, zone, nodata, source: "SRTM_30M" }` | **Real raster-derived** (`teesta_elevation.tif`); `400` if outside `TEESTA_BBOX`, `422` on invalid coords |
| `GET /api/v1/terrain/slope` | `lat: float, lon: float` | `{ lat, lon, slope_deg, regime, source: "HORN_UTM45N" }` | **Real raster-derived** (`slope.tif`) |
| `GET /api/v1/terrain/zones` | `aoi?: AOIId` | `TerrainZoneSummary[]` | **Real raster-derived** (zonal stats over 5 polygons) or seeded fallback |
| `GET /api/v1/terrain/isolation-9sector` | `settlement_id?: str` or `lat, lon, radius_km=5.0` | `NineSectorCell[]` + `target` metadata | **Real raster-derived** (enables all 11 settlements, not just `singtam`/`jalpaiguri`!) |
| `GET /api/v1/terrain/transect` | `preset_id?: str` or `lat1, lon1, lat2, lon2, samples=120` | `TransectPreset` | **Real raster-derived** (Haversine profile from 30m DEM/slope) |

*Error Cases:* `400 OutOfBoundsCoordinate` outside `[26.10, 28.10] × [87.70, 89.10]`, `422` validation error, `503` if raster missing (or explicit `"mode": "DEMO_FALLBACK"` header/field when fallback is enabled).

---

## 9. Testing & Acceptance Plan

1. **Raster Integrity & Checksum Tests:** Verify SHA-256 of `teesta_elevation.tif` and `slope.tif`, `5040×7200` dimensions, `EPSG:4326`, `-32767.0` NoData.
2. **Known-Coordinate Tests:** Assert `siliguri` (`26.7271, 88.3953`) = `125.0m ± 1m` (`<150m` plains) and `gangtok` (`27.3314, 88.6138`) = `1648.0m ± 1m` (`10.00°` slope).
3. **CRS & Slope Tests:** Verify `slope_utm45n.tif` is `EPSG:32645` (`30.0m × 30.0m`) and Horn slope values lie in `[0°, 90°]`.
4. **NoData & Out-of-Bounds Tests:** Query `(30.0, 88.5)` -> `400`; verify `-32767.0` pixels are never coerced to `0.0m`.
5. **Transect & 9-Sector Determinism Tests:** Assert `sevoke_gorge` Haversine length and 9-sector ranks `1..9` are deterministic across repeated calls.
6. **Windows Compatibility Tests:** Test both `rasterio` and `_PILRasterSource` fallback paths.

---

## 10. Risks, Unresolved Questions & Implementation Sequence

- **Risks:** (1) `teesta_elevation.tif` + `slope.tif` total `170.11 MB` — decide whether to reference BHOOMI's path via `TERRAIN_DATA_DIR` env var or copy into `VARSHA-DEMO/backend/data/raster/`; (2) VARSHA's hardcoded `elevationM`/`slopeDeg` in `settlements.ts` differ from exact 30m pixel values (e.g. `singtam` `358m` vs `419m`).
- **Recommended Sequence:** (1) Configure `TERRAIN_DATA_DIR` + `TerrainService` with lazy/singleton loading + `_PILRasterSource` fallback; (2) Implement `/api/v1/terrain/*` schemas & endpoints; (3) Add comprehensive `pytest` suite; (4) Wire optional frontend adapter in `BhoomiTerrainPage.tsx`.

---

## 11. Explicit Implementation Readiness Decision

**DECISION: READY FOR PHASE 3C IMPLEMENTATION PLANNING**
