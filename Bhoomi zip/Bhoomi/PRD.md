# Product Requirements Document (PRD)
## Project BHOOMI: Teesta River Basin Terrain & Elevation Intelligence Platform

**Document Version:** `2.1.0`  
**Classification:** Operational Geospatial Specification  
**Status:** Approved & Shipped  

---

## 1. Executive Summary & Product Vision

### 1.1 Background
The **Teesta River Basin** in Eastern Himalayas (stretching across Sikkim and Northern West Bengal) represents one of the world's most hydro-geologically volatile corridors. Characterized by vertical relief spanning from 85 meters above mean sea level in the Jalpaiguri alluvial plains to over 2,800 meters in high-alpine Sikkim, the corridor is plagued by seasonal monsoon flash floods and high-magnitude Glacial Lake Outburst Floods (GLOFs)—such as the catastrophic South Lhonak Lake breach of October 2023 that severed National Highway 10 (NH-10) and destroyed multiple hydro-power dams.

### 1.2 Vision Statement
**BHOOMI** is the high-precision topographical intelligence platform designed to ingest SRTM 30m radar elevation rasters, synthesize metric slope gradients, and compute deterministic terrain isolation sequences. BHOOMI delivers a real-time, interactive **4-Screen Tactical Command Simulator** that enables disaster authorities, field commanders, and downstream AI models to identify which settlements, gorge chokepoints, and sub-sectors become physically cut off first as floodwaters rise.

---

## 2. Target User Personas

| Persona | Role | Key Needs | Primary Workflow |
| :--- | :--- | :--- | :--- |
| **Col. R. Sharma** | *Military Logistics & BRO Commander* | Needs immediate visibility into NH-10 gorge severance points (Sevoke, 29th Mile, Teesta Bazar). | Uses 4-Screen Command Grid to compare Normal vs. Severe flood depths; evaluates 2D cross-section profiles. |
| **Dr. P. Mukherjee** | *State Disaster Management (SDMA) Analyst* | Requires empirical data on which sub-sectors around Jalpaiguri or Singtam submerge earliest. | Queries `/terrain/local-isolation` to export isolation rankings; reviews safe high-ground HLZ evacuation zones. |
| **DevOps / AI Lead** | *Downstream Systems Engineer* | Needs standard RFC-7946 GeoJSON containing terrain classifications and isolation flags. | Pulls `/terrain/export-geojson` for ingestion into power grid outage models (`ANDHERA`) and rescue routing (`FLOODWATCH`). |

---

## 3. Product Scope & Boundary Conditions

### 3.1 Strict In-Scope Capabilities
- Ingestion of raw SRTM 30m (1-arc-second) elevation tiles covering `26.10°N–28.10°N, 87.70°E–89.10°E`.
- Production of verified GeoTIFF rasters: `teesta_elevation.tif` and `slope.tif` (Horn's metric slope).
- Hydrological valley floor difference matrix generation.
- FastAPI REST service providing point queries, batch queries, local isolation rankings, transect profiles, and GeoJSON exports.
- Full-viewport 4-Screen tactical Leaflet simulator with lockstep pan/zoom synchronization and fullscreen expand mode.
- Single-command dev launcher (`npm run dev`) and complete 32-test automated verification suite.

### 3.2 Out-of-Scope (Strict Demarcation)
- Dynamic hydrodynamic hydrodynamic modeling based on numerical rainfall or stream gauge discharge.
- Power grid and electrical substation infrastructure monitoring (owned by downstream `ANDHERA RADAR`).
- Road graph vehicle routing and survivor rescue allocation (owned by downstream `FLOODWATCH AI`).

---

## 4. Functional Requirements (FR)

### FR-1: 30m SRTM Raster Processing Engine
- **FR-1.1**: The system must ingest 9 raw 1°×1° SRTM tiles (`N26E087` through `N28E089`) without altering raw archive tiles.
- **FR-1.2**: Must generate `data/output/teesta_elevation.tif` (AMSL meters) and `data/output/slope.tif` (degrees) with strictly aligned bounding boxes and resolutions.
- **FR-1.3**: Horn’s metric algorithm must be executed over projected coordinates (UTM 45N / `EPSG:32645`) to eliminate latitudinal degree-to-meter distortion.

### FR-2: 4-Screen Split Tactical Command Grid
- **FR-2.1**: The UI must display a responsive `2×2` command grid occupying `100vh` viewport height.
- **FR-2.2**: Each screen must represent an autonomous scenario:
  - **Screen 1 (Normal Baseline)**: Fixed at `+0m` datum (dry channel + hypsometric relief + safe HLZ flats).
  - **Screen 2 (Monsoon Surge)**: Fixed at `+6m` rise (plain lateral expansion + steep slope runoff hazard $\ge 25^\circ$).
  - **Screen 3 (Severe Flooded)**: Fixed at `+18m` rise (canyon bottlenecks + alluvial plain inundation).
  - **Screen 4 (Analyze Yourself)**: User-controlled custom sandbox with `0m` to `+30m` rise slider.
- **FR-2.3**: Every panel must display its own live overlay opacity slider (`0%–100%`) and submerged area telemetry badge (`sq. km` and `%`).

### FR-3: Multi-Screen Synchronization & Expand Mode
- **FR-3.1**: Panning or zooming any of the 4 maps must instantly pan/zoom the remaining 3 maps in lockstep when `Sync ON`.
- **FR-3.2**: A header toggle button must allow seamless switching to `Sync: Independent` mode.
- **FR-3.3**: Clicking `⛶ Expand` on any panel (or pressing keys `1`, `2`, `3`, `4`) must expand that panel to 100% viewport, triggering `map.invalidateSize()` to re-render sharp tiles.
- **FR-3.4**: A `⊞ Back to 4-Grid (Esc)` button and the `Escape` key must immediately restore the 2×2 grid layout.

### FR-4: Dynamic Local Sub-Sector Isolation Analyzer
- **FR-4.1**: For any selected settlement or arbitrary clicked coordinate `(lat, lon)`, extract a $10\,\text{km} \times 10\,\text{km}$ bounding box ($\pm 5\,\text{km}$).
- **FR-4.2**: Partition the area into 9 geographic sub-sectors: *Core (Center 1km), North, North-East, East, South-East, South, South-West, West, North-West*.
- **FR-4.3**: Compute mean elevation, mean slope, local relief, critical rise height to inundate, and deterministic isolation rank ($1^{\text{st}}$ to $9^{\text{th}}$).
- **FR-4.4**: Provide clean downstream prediction flags: `"isolated_likely"` vs `"terrain_safe"`.

### FR-5: 2D Elevation Cross-Section Transect Tool
- **FR-5.1**: Allow users to click Point A and Point B on the map or pick verified presets (*Sevoke Gorge, Teesta Bazar, Rangpo Valley, Jalpaiguri*).
- **FR-5.2**: Interpolate 120 equidistant points along the geodesic line, sampling exact elevation and slope.
- **FR-5.3**: Render an interactive HTML5 Canvas cross-section showing ground profile, thalweg datum, animated waterline, and inundated pool area.
- **FR-5.4**: Hovering over the transect canvas must scrub a synchronized highlight marker across the map in real time.

### FR-6: 10 Landmark Settlement Telemetry Dock
- **FR-6.1**: Bottom dock must contain 10 strategic Teesta Corridor settlements: *Jalpaiguri, Siliguri, Sevoke, Bagrakote, Teesta Bazar, Kalimpong, Rangpo, Singtam, Gangtok, Mangan*.
- **FR-6.2**: Clicking any settlement must center the maps, trigger `/terrain/point`, and load the local isolation sequence.

### FR-7: Standard RFC-7946 GeoJSON Exporter
- **FR-7.1**: Expose `GET /terrain/export-geojson` returning a validated GeoJSON `FeatureCollection` containing all 10 settlements with full terrain properties and `bhoomi_prediction` flags.
- **FR-7.2**: Header must offer a direct download button for downstream consumption.

### FR-8: Single-Command Developer Workflow
- **FR-8.1**: The application must start cleanly via `npm run dev` by dispatching to the verified Python virtual environment without manual shell configuration.

---

## 5. Non-Functional Requirements (NFR)

- **NFR-1 (Performance)**: Point query latency must not exceed 50ms; 2D transect generation must complete in under 200ms.
- **NFR-2 (Frontend Smoothness)**: Offscreen Canvas 2D raster updates on Screen 4 must maintain 60 FPS during water-rise slider adjustments.
- **NFR-3 (Robustness & Fallback)**: The raster engine must automatically fall back to pure-Python `PIL.Image` TIFF parsing if Windows Application Control (WDAC) blocks unsigned C/Cython dynamic libraries.
- **NFR-4 (Scientific Integrity)**: All UI components must display the disclaimer:
  > *"DEM Water-Level Rise Sensitivity (Elevation-Only Simulation) — Topographical bathtub sensitivity order from 30m DEM. Full flood prediction requires dynamic rainfall and river discharge."*
- **NFR-5 (Privacy & Clean Handover)**: No personal names, hardcoded Windows user paths, or leaked API secrets shall exist in the repository.
- **NFR-6 (Air-Gapped Field Readiness)**: All core raster analytics must operate offline without requiring an active internet connection.

---

## 6. Success Metrics & Acceptance Criteria

1. **Automated Verification**: 100% pass rate across all 32 unit and integration tests (`pytest tests/`).
2. **Spatial Accuracy**: Verified elevation values match official SRTM GL1 benchmark datums (Siliguri ~118m, Jalpaiguri ~85m, Gangtok ~1650m).
3. **Multi-Screen UX**: Flawless 4-way synchronization with zero recursive jitter and instantaneous expand/collapse transitions.
4. **Developer Experience**: New team members can clone the repo and run the full stack with `npm run dev` in under 30 seconds.
