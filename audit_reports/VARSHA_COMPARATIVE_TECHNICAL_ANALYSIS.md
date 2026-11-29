# VARSHA COMPARATIVE TECHNICAL ANALYSIS — BHOOMI vs. JATAYU AI

**Audit Date:** 2026-11-28  
**Projects Compared:**
1. **Project 1 — BHOOMI** (`e:\project\VARSHA\Bhoomi zip\Bhoomi`)
2. **Project 2 — JATAYU AI** (`e:\project\VARSHA\JATAYU-AI\JATAYU-AI`)

---

## 1. Side-by-Side Technical Comparison

| Dimension | Project 1: BHOOMI | Project 2: JATAYU AI |
| :--- | :--- | :--- |
| **Primary Mission** | Bare-earth terrain intelligence & 4-screen water-rise sensitivity simulator for Teesta Corridor | Full-stack multi-sensor disaster response, flood/outage detection, multi-modal rescue routing, & SITREP PDF platform |
| **Geographic Scope** | Fixed Teesta Corridor (`26.10°N–28.10°N`, `87.70°E–89.10°E`) | Multi-basin India presets (Teesta, Brahmaputra, Kosi, Ganga) + custom AOI |
| **Frontend Stack** | Monolithic 2,387-line HTML/CSS/JS (`index.html`), Leaflet 1.9.4 CDN, HTML5 Canvas | Modular React 19 + TypeScript + Vite 8 + Tailwind CSS 4 + React-Leaflet + Recharts (11 pages, 7 components) |
| **Backend Stack** | FastAPI + Uvicorn + NumPy/SciPy/Rasterio/Pillow | FastAPI + Uvicorn + 14 routers + 9 engines + 11 external services + ReportLab |
| **Persistence** | File-backed GeoTIFFs (`5040×7200`), `.npz` cache, JSON/CSV | SQLite (`jatayu.db`, 5 tables) + GeoJSON/GeoTIFF/HDF5 + JSON/CSV/PDF |
| **Data Self-Containment** | **High** — All 9 SRTM 30m tiles + derived elevation/slope GeoTIFFs + `sim_cache.npz` bundled locally | **Low** — OSM GeoJSON & GloFAS JSON cached, but DEM GeoTIFFs, SAR GeoTIFFs, & VIIRS HDF5s are absent (require live download + tokens) |
| **Analytical Depth** | Focused: Horn's metric slope (UTM 45N), HAND proxy (`valley_diff`), 9-sector local isolation, 2D geodesic transect | Broad: SAR Lee/Otsu flood + shadow exclusion, NetworkX Tobler-impedance routing, Rail+HLZ multimodal, VIIRS VNP46A2, GloFAS hydrographs, weighted priority scoring |
| **Test Suite Health** | 17/17 unit/deliverable tests pass; 15 API tests blocked by Python 3.14 `TestClient` hang (all 8 handlers verified directly) | 82 tests total: 51 pass offline; 31 fail/blocked due to missing DEM/VIIRS, `EARTHDATA_TOKEN`, offline network, and `flood_engine.py` `NameError` |
| **Security Posture** | No auth, no CORS, no secrets | No auth, hardcoded localhost CORS, no hardcoded secrets |

---

## 2. Category-by-Category Evaluation

### 2.1 Technical Sophistication & Architecture Quality
- **JATAYU AI is significantly more sophisticated** architecturally. It implements a clean layered backend (`api/` -> `engines/` -> `services/` -> `models/`), SQLite job/scene tracking, multi-modal graph routing (`NetworkX` + Tobler's hiking function slope impedance), multi-sensor satellite pipelines, and a typed React 19 SPA.
- **BHOOMI is simpler but tighter** within its narrow domain. Its offline raster pipeline cleanly separates data collection, preprocessing, Horn's metric slope in UTM 45N, and in-memory serving, plus a clever `_PILRasterSource` fallback when GDAL/Rasterio C-extensions are blocked on Windows.

### 2.2 Feature Completeness & Demo Readiness
- **BHOOMI is more demo-ready offline right now:** Because its 30m SRTM elevation (`30 MB`), slope (`148 MB`), and `sim_cache.npz` (`1 MB`) are bundled on disk, starting `uvicorn src.api.main:app` immediately serves the 4-screen simulator, transect tool, and all 8 API endpoints with zero external credentials. (Only basemap tiles/Leaflet CDN require internet unless cached.)
- **JATAYU AI has higher feature breadth, but lower out-of-the-box demo readiness:** Its routing, GloFAS early warning, priority ranking, and SITREP PDF work out-of-the-box using cached OSM/GloFAS files, **but** its headline Flood Analysis, HLZ detection, VIIRS Night-Light, and 4-Grid Satellite pages fail or degrade offline/without `EARTHDATA_TOKEN` and pre-seeded DEM/SAR GeoTIFFs.

### 2.3 Code Quality, Security & Scalability
- Both projects lack API authentication and rate limiting.
- **BHOOMI** scales poorly in memory per worker (preloads ~180 MB+ of full-resolution NumPy arrays per process, and `sim_grid` returns a ~3 MB JSON payload), and its frontend is a 2,387-line single HTML file.
- **JATAYU AI** has better frontend modularity, but suffers from a critical `NameError` in `flood_engine.py:129`, missing `requirements.txt` packages (`reportlab`, `python-dotenv`), and 100+ leftover test artifacts in `backend/data/geojson/`.

---

## 3. Overlap, Integration Feasibility, and Recommendation

### 3.1 Feature Overlap
Both projects target the **Teesta River Corridor** and overlap in:
1. **DEM Elevation & Horn's Slope Computation** (BHOOMI uses 30m SRTM; JATAYU AI uses 90m Copernicus GLO-90).
2. **Stage-Rise / Water-Level Inundation Sensitivity** (BHOOMI's 4-screen simulator vs. JATAYU AI's `ScenarioAnalysisParams` in `flood_engine.py`).
3. **Settlement Isolation Analysis** (BHOOMI's 9-sector topographic isolation vs. JATAYU AI's topological NetworkX road-severance isolation).

### 3.2 Which Project is Stronger & Has Greater Potential?
- **Technically Stronger Today (Reliability & Self-Containment):** **BHOOMI** for its deterministic, verified 30m bare-earth terrain engine that works out-of-the-box.
- **Technically Stronger Architecture & Greater Long-Term Potential:** **JATAYU AI**, by a wide margin. It already encompasses multi-sensor SAR/optical/night-light ingestion, true road/rail/HLZ graph routing, GloFAS river discharge forecasting, and automated SITREP PDF reporting—all things BHOOMI explicitly marks as out-of-scope (`PRD.md §3.2`).

### 3.3 Should They Be Integrated or Remain Independent?
- **Integration is technically feasible and architecturally aligned**—in fact, BHOOMI's `README.md` and `PRD.md` explicitly design BHOOMI as the upstream terrain foundation feeding downstream `ANDHERA RADAR` and `FLOODWATCH AI` systems, which are exact conceptual matches for JATAYU AI's flood and isolation engines.
- **However, they should NOT be merged into a single monolith.**
  - **Recommended Pattern:** Keep both repositories independent, and optionally consume **BHOOMI's 30m `teesta_elevation.tif` / `slope.tif` or `/terrain/point` & `/terrain/export-geojson` APIs** as a high-resolution local DEM provider inside JATAYU AI's `terrain_engine.py` (replacing JATAYU AI's brittle runtime AWS S3 Copernicus 90m download for the Teesta basin).
  - **Integration Risks:**
    1. *CORS Failure:* BHOOMI lacks `CORSMiddleware`.
    2. *Resolution/CRS Alignment:* BHOOMI is 30m SRTM (`EPSG:4326`, `5040×7200`); JATAYU AI uses 90m Copernicus DEM. Mixing them requires consistent resampling.
    3. *Geographic Coverage Mismatch:* BHOOMI is hardcoded to `TEESTA_BBOX`; JATAYU AI supports 7 Indian river basins.
