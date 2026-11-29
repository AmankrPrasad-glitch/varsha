# BHOOMI — Terrain & Elevation Intelligence System

> **Subsystem**: Disaster Rescue Terrain Intelligence Platform  
> **Study Area**: Teesta River Corridor (Sikkim Himalayas to North Bengal Plains)  
> **Geographic Extent**: `26.10° N – 28.10° N`, `87.70° E – 89.10° E` (`EPSG:4326`)

### 📚 Official Documentation Suite
- **[System Architecture (ARCHITECTURE.md)](ARCHITECTURE.md)**: Deep dive into geodetic CRS, dual-path raster backend, 4-screen Leaflet synchronization engine, and downstream decoupling.
- **[Product Requirements Document (PRD.md)](PRD.md)**: Functional and non-functional requirements, target user personas, and acceptance criteria.
- **[REST API Reference (API_REFERENCE.md)](API_REFERENCE.md)**: Comprehensive endpoint specifications, request parameters, JSON schemas, and error codes.
- **[Deployment & Operations (DEPLOYMENT.md)](DEPLOYMENT.md)**: Local quick-start, Docker containerization, Nginx reverse proxy, and air-gapped field deployment.
- **[Contributing Guidelines (CONTRIBUTING.md)](CONTRIBUTING.md)**: Developer workflow, coding standards, and running the 32-test automated suite.

---

## 1. Project Overview & Scientific Scope

**BHOOMI** (*Earth / Land* in Sanskrit) is the foundational terrain intelligence module for the flood-disaster response and rescue ecosystem in the trans-Himalayan Teesta River basin.

```
+-----------------------------------------------------------------------------------+
|                                 DISASTER PLATFORM                                 |
+-----------------------------------------------------------------------------------+
|                                                                                   |
|  +--------------------+        +---------------------+                            |
|  |    BHOOMI (DEM)    | -----> |   ANDHERA RADAR     | (SAR Cloud-Penetrating     |
|  |  (Elevation/Slope) |        | (Surface Water Ext) |  Flood Detection)          |
|  +--------------------+        +---------------------+                            |
|             \                             /                                       |
|              \                           /                                        |
|               v                         v                                         |
|          +--------------------------------------+                                 |
|          |     FLOODWATCH AI Priority Engine    | (Rescue Prioritization,         |
|          |   (Vulnerability & Route Isolation)  |  Road Network Graphs)           |
|          +--------------------------------------+                                 |
+-----------------------------------------------------------------------------------+
```

> [!IMPORTANT]
> **Scientific Integrity & Responsibility Boundary**:  
> BHOOMI is strictly a **terrain intelligence module**, *NOT* an independent flood prediction or community isolation engine. Elevation alone cannot predict inundation without rainfall, river discharge, and dam operations; nor can it predict village isolation without road graphs and transport networks.  
> BHOOMI provides the authoritative topographic foundation: bare-earth elevation, metric slope gradients, and morphological susceptibility zonations.

---

## 2. Directory Architecture

```text
BHOOMI/
│
├── package.json                              # Single-command launcher (npm run dev / npm test)
├── config.py                                 # Central configuration (paths, CRS, NoData)
├── requirements.txt                          # Python dependencies
├── README.md                                 # Complete documentation & pipeline guide
├── ARCHITECTURE.md                           # Comprehensive technical system architecture
├── PRD.md                                    # Product requirements document
├── API_REFERENCE.md                          # REST API specification & JSON schemas
├── DEPLOYMENT.md                             # Production, Docker, & air-gapped deployment
├── CONTRIBUTING.md                           # Contributor guidelines & testing practices
├── Dockerfile                                # Multi-stage production container specification
├── .dockerignore                             # Build context exclusions
├── .gitignore                                # Exclusions for cache & binary artifacts
│
├── data/
│   ├── raw/
│   │   └── srtm/
│   │       └── downloaded_tiles/             # [IMMUTABLE] Original SRTM 1-arcsec .tif tiles
│   ├── processed/
│   │   ├── teesta_elevation.tif              # Intermediate reference DEM
│   │   └── slope_utm45n.tif                  # Metric slope raster in UTM Zone 45N
│   └── output/
│       ├── teesta_elevation.tif              # Clean, merged, cropped study-corridor DEM (EPSG:4326)
│       └── slope.tif                         # Aligned metric slope raster in degrees (EPSG:4326)
│
├── src/
│   ├── data_collection/
│   │   ├── inspect_tiles.py                  # Step 1: Tile validation, deduplication & coverage check
│   │   ├── download_dem.py                   # SRTM tile naming & coordinate tools
│   │   └── dem_validator.py                  # General raster integrity validator
│   │
│   ├── preprocessing/
│   │   ├── build_dem.py                      # Step 2: Mosaicing, void-safe handling & BBox cropping
│   │   ├── dem_preprocessor.py               # Preprocessor class & geometry masking engine
│   │   └── metadata_generator.py             # JSON metadata generator
│   │
│   ├── terrain_analysis/
│   │   ├── analyze_terrain.py                # Step 3: Metric slope (Horn's), zoning & stats
│   │   ├── regional_isolation_ranking.py     # Regional Terrain Isolation Sequence Engine (5 distinct zones)
│   │   ├── elevation.py                      # Elevation statistics & profiling
│   │   ├── slope.py                          # Slope calculation tools
│   │   └── low_lying.py                      # Low-lying depression delineation
│   │
│   ├── visualization/
│   │   ├── generate_maps.py                  # Step 4: Publication-grade 300 DPI cartographic maps
│   │   ├── sim_grid.py                       # Simulation Grid Engine (504x720 downsampling & valley floor proxy)
│   │   └── static/
│   │       └── index.html                    # Dark-Mode Tactical GIS Interactive Simulation Dashboard & Isolation Sequence Drawer
│   │
│   └── api/
│       ├── main.py                           # FastAPI REST delivery service & simulator host
│       └── terrain_service.py                # Bare-earth elevation & slope point/batch query service
│
├── outputs/
│   ├── maps/
│   │   ├── elevation_preview.png             # 2-Panel 300 DPI map: Shaded relief & slope
│   │   └── terrain_classification.png        # Topographic susceptibility classification map
│   ├── reports/
│   │   ├── data_sources.md                   # Comprehensive dataset & methodology report
│   │   ├── terrain_summary.json              # Area breakdown by elevation & slope classes
│   │   ├── isolation_ranking.csv             # Regional Terrain Isolation Sequence (CSV report)
│   │   └── isolation_ranking.json            # Regional Terrain Isolation Sequence (JSON report)
│   └── metadata/
│       └── terrain_metadata.json             # ISO & GIS metadata record with complete lineage
│
└── tests/
    ├── test_outputs.py                       # Automated verification tests for all deliverables
    ├── test_api.py                           # REST API & Simulation Grid endpoint integration tests
    ├── test_dem_validator.py                 # Validator unit tests
    ├── test_dem_preprocessor.py              # Preprocessing unit tests
    └── test_metadata_generator.py            # Metadata generation unit tests
```

---

## 3. Environment & Quick Start Guide

### Prerequisites
- Windows 10/11, Linux, or macOS
- Python `3.12.x`
- Node.js (Optional, enables single-command `npm run dev`)

### Quick Start (Single Command)
```powershell
# Launch interactive 4-Screen Tactical Command Grid on http://127.0.0.1:8000
npm run dev
```

### Alternatively (Python Virtual Environment)
```powershell
# Navigate to the repository root
cd path/to/Bhoomi

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Launch server
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir src
```

---

## 4. End-to-End Execution Pipeline

Run each stage sequentially to reproduce all deliverables from raw tiles:

### Stage 1: Inspect & Verify Raw Tiles
Scans `data/raw/srtm/downloaded_tiles/`, detects and skips accidental duplicate tiles (e.g. files with `(1)` or `(2)`), and verifies that all 9 tiles covering `26.10°N–28.10°N` and `87.70°E–89.10°E` are present.
```powershell
python src/data_collection/inspect_tiles.py
```

### Stage 2: Build Merged & Cropped Study DEM
Mosaics the 9 tiles, crops to the exact Teesta study bounding box, safely preserves void/NoData values without zero-substitution, and exports `data/output/teesta_elevation.tif`.
```powershell
python src/preprocessing/build_dem.py
```

### Stage 3: Compute Metric Slope & Topographic Zoning
Reprojects to `EPSG:32645` (UTM Zone 45N) for conformal metric $dx/dy$, computes Horn's 8-neighbour slope in degrees, reprojects back to align with the elevation grid (`data/output/slope.tif`), and saves the statistical report to `outputs/reports/terrain_summary.json`.
```powershell
python src/terrain_analysis/analyze_terrain.py
```

### Stage 4: Generate Publication Cartographic Maps
Renders two 300 DPI publication maps in `outputs/maps/`:
- `elevation_preview.png`: 2-panel figure showing elevation shaded relief with key corridor markers and terrain slope in degrees.
- `terrain_classification.png`: Zonal stratification map highlighting low-lying plains vs. steep mountain hazard slopes.
```powershell
python src/visualization/generate_maps.py
```

### Stage 5: Run Automated Verification Tests
Runs the test suite (32 unit & integration tests) to verify deliverable integrity, API contracts, cross-section transects, and RFC-7946 GeoJSON exports:
```powershell
python -m pytest tests/ -v
```

### Stage 6: Launch Interactive Teesta Tactical Simulator & Command Viewer
Launches the FastAPI backend and dark-mode Leaflet tactical command viewer:
```powershell
.\venv\Scripts\uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload
```
Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser to interact with:
- **Leaflet Tactical Command Map**: Multi-basemap support (Satellite Hybrid, Crisp Topo, Tactical Dark) with hardware-accelerated raster overlays.
- **DEM Water-Level Rise Sensitivity Simulation ($0\text{m}$ to $+30\text{m}$)**: Dynamic bare-earth elevation sensitivity relative to local valley floor thalwegs.
- **Dynamic 2D Elevation Cross-Section Transects**: Interactive map drawing tool and presets (Sevoke Gorge, Teesta Bazar, Rangpo Valley, Jalpaiguri Plain) showing real-time 2D topographic profiles with the simulated water level overlaid.
- **Dynamic Micro-Sector & Macro Isolation Rankings**: 9-sector real-time $10\text{km} \times 10\text{km}$ susceptibility rankings around any settlement or map coordinate.
- **RFC-7946 GeoJSON Exporter**: 1-click download of all 10 monitored settlements with 30m elevation, slope, local relief, and `bhoomi_prediction` (`"isolated_likely"` vs. `"terrain_safe"`).

---

## 5. REST API Endpoints Specification

| Method | Endpoint | Description | Query / Body Parameters | Response Format |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` & `/simulator` | Serves the Leaflet Tactical Command Simulation interface | None | `text/html` |
| `GET` | `/health` | System health, 30m grid geometry ($5040 \times 7200$), CRS, and bounding box | None | `application/json` |
| `GET` | `/simulation/grid` | Web-optimized $504 \times 720$ downsampled elevation, slope, and landmark vectors | None | `application/json` |
| `GET` | `/terrain/point` | Sub-millisecond 30m point sample (elevation, metric slope, relief context) | `lat`, `lon`, `name?`, `window_radius?` | `application/json` |
| `POST` | `/terrain/batch` | Batch multi-coordinate evaluation with relative relief differentials | `{"points": [{"lat", "lon", "name"}]}` | `application/json` |
| `GET` | `/terrain/metadata` | Complete dataset lineage, bounding box, vertical datum, and processing history | None | `application/json` |
| `GET` | `/terrain/isolation-ranking` | Deterministic 5-zone Regional Terrain Isolation Sequence table | None | `application/json` |
| `GET` | `/terrain/local-isolation` | Dynamic 9-sector local isolation rankings ($10\text{km} \times 10\text{km}$) around target | `lat`, `lon`, `radius_km?`, `name?` | `application/json` |
| `GET` | `/terrain/transect` | 2D bare-earth elevation cross-section profile, distance, and relief metrics | `lat1`, `lon1`, `lat2`, `lon2`, `samples?` | `application/json` |
| `GET` | `/terrain/export-geojson` | Standard RFC-7946 FeatureCollection GeoJSON for all 10 corridor settlements | `download: bool = false` | `application/geo+json` |

---

## 6. Teesta Corridor Analytical Findings

| Classification Tier | Criteria | Area ($\text{km}^2$) | % of Corridor | Rescue Significance |
| :--- | :--- | :---: | :---: | :--- |
| **Low-lying Plains** | Elev $< 150\text{ m}$ | $10,199.28$ | $35.63\%$ | Siliguri, Jalpaiguri, Cooch Behar alluvial plains. |
| **Foothills / Terai** | Elev $150 - 600\text{ m}$ | $2,461.50$ | $8.60\%$ | Alluvial fans, transition zone, flash runoff debouchment. |
| **Mid-hills & Gorges** | Elev $600 - 2000\text{ m}$ | $5,090.97$ | $17.78\%$ | Teesta gorge (Melli, Kalimpong, Singtam, Rangpo). |
| **High Himalayan Alpine** | Elev $> 2000\text{ m}$ | $10,875.86$ | $37.99\%$ | Glacial lakes (South Lhonak Lake), high peaks ($8,252\text{ m}$). |
| **Flat Floodplains** | Slope $< 3^\circ$ | $10,174.93$ | $35.54\%$ | Primary water stagnation and inundation accumulation zone. |
| **Steep Mountain Slopes** | Slope $> 25^\circ$ | $8,400.60$ | $29.34\%$ | High debris flow, landslide hazard, and road cuts (NH-10). |
| **High Inundation Susceptibility** | Elev $< 150\text{ m}$ & Slope $< 3^\circ$ | **$8,999.89$** | **$31.44\%$** | Slow-draining agricultural & settlement plains. |
| **Landslide & Road Severance** | Elev $\ge 600\text{ m}$ & Slope $\ge 25^\circ$ | **$8,074.13$** | **$28.20\%$** | Flash flood ravines, highway severance points. |

---

## 7. Downstream Integration Guide

### 6.1 Integration with `ANDHERA RADAR` (SAR Flood Detection)
`ANDHERA RADAR` ingests Sentinel-1 C-band Synthetic Aperture Radar (SAR) Ground Range Detected (GRD) data to detect surface water through monsoon cloud cover.
- **Direct Raster Alignment**: `teesta_elevation.tif` and `slope.tif` are exported on the exact `EPSG:4326` grid ($5040 \times 7200$, bounds `[87.70, 26.10, 89.10, 28.10]`). `ANDHERA RADAR` can directly stack SAR backscatter ($\sigma^\circ$) with BHOOMI without reprojection or resampling.
- **Terrain Shadow & Layover Masking**: In steep valleys (where BHOOMI slope $> 25^\circ$), radar backscatter suffers from radar shadow and layover. Downstream radar algorithms use `slope.tif` to mask false water positives caused by shadow.
- **HAND (Height Above Nearest Drainage)**: Topographic indicators in `terrain_summary.json` filter radar specular reflections on flat asphalt roads in plains from genuine standing floodwater.

### 6.2 Integration with `FLOODWATCH AI Priority Engine` (Rescue Routing)
`FLOODWATCH AI Priority Engine` fuses satellite water extent with community demographics and infrastructure graphs to dispatch rescue teams.
- **Accessibility & Helicopter Landing Zones (HLZ)**: High-priority rescue zones require flat terrain ($< 3^\circ$ slope) on high ground (elev $> 150\text{ m}$). BHOOMI slope and elevation layers delineate safe evacuation high-points above flood levels.
- **Road Severance Risk Assessment**: Intersection of NH-10 and rural lifelines with BHOOMI's Landslide/Runoff Zone ($\ge 600\text{ m}$ and $\ge 25^\circ$) flags vulnerable road links before they are physically blocked by monsoon landslides.
- **Automated Metadata Ingestion**: `outputs/metadata/terrain_metadata.json` provides machine-readable coordinate reference systems, bounding boxes, and vertical units for immediate programmatic parsing.
