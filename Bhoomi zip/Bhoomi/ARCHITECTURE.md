# BHOOMI Architecture Specification
## Teesta River Basin High-Resolution Terrain & Elevation Intelligence System

---

## 1. Executive System Overview

**BHOOMI** (Sanskrit/Hindi for *Earth/Terrain*) is a specialized geospatial intelligence engine engineered to deliver sub-meter elevation sensitivity, projected metric slope computations, dynamic local isolation sequence rankings, and multi-scenario tactical inundation simulation across the **Teesta River Corridor** (spanning Northern West Bengal and Sikkim: `26.10°N–28.10°N, 87.70°E–89.10°E`).

The system serves as the foundational **topographical ground-truth layer** in disaster response and emergency relief pipelines, providing downstream autonomy modules (e.g. power-grid outage detectors and multi-sensor evacuation routers) with validated terrain safety determinations (`"isolated_likely"` vs. `"terrain_safe"`).

```mermaid
flowchart TD
    subgraph DataIngestion ["1. Data Ingestion & Tile Verification"]
        A["SRTM 1-Arc-Second Tiles (30m HGT)"] --> B["Inspector & Sanity Validator"]
        B --> C["Mosaic & Reprojection Engine"]
    end

    subgraph CoreProcessing ["2. Analytical Geospatial Pipeline"]
        C --> D["Elevation Grid (data/output/teesta_elevation.tif)"]
        D --> E["Horn's Metric Slope Calculation (data/output/slope.tif)"]
        D --> F["Hydrological Valley Floor Difference Matrix (valley_diff)"]
    end

    subgraph ServiceLayer ["3. High-Performance API Tier (FastAPI)"]
        D & E & F --> G["TerrainService Dual-Path Raster Core"]
        G --> H["Point & Batch Query Engine"]
        G --> I["Local Sub-Sector Isolation Analyzer"]
        G --> J["2D Elevation Cross-Section Transect Engine"]
        G --> K["Simulation Grid Generator (504x720 Downsampled Matrix)"]
        G --> L["RFC-7946 GeoJSON FeatureCollection Exporter"]
    end

    subgraph PresentationTier ["4. Tactical Command Simulator (Leaflet 4-Screen)"]
        H & I & J & K & L --> M["4-Screen Split Tactical Grid (100vh)"]
        M --> N["Screen 1: Baseline Datum (+0m)"]
        M --> O["Screen 2: Monsoon Surge (+6m)"]
        M --> P["Screen 3: Severe Flooded (+18m)"]
        M --> Q["Screen 4: Custom Analysis Sandbox (0-30m)"]
    end
```

---

## 2. Geodetic & Spatial Coordinate Reference System (CRS)

The Teesta River Corridor transitions within less than 150 kilometers from low-elevation Terai floodplains (Jalpaiguri at ~85 m AMSL) to high-gradient Himalayan gorges and alpine valleys (North Sikkim above 2,800 m AMSL). This extreme vertical relief requires strict spatial consistency:

| Attribute | Specification | Justification |
| :--- | :--- | :--- |
| **Geographic Extent** | `26.10°N – 28.10°N`, `87.70°E – 89.10°E` | Covers entire Teesta catchment from Indo-Bangladesh border to Sikkim glaciers |
| **Spatial Resolution** | `1 arc-second (~30 meters)` | SRTM GL1 native spatial granularity |
| **Vertical Reference** | **EGM96 Geoid** (AMSL in meters) | Global standard vertical datum for SRTM elevation products |
| **Storage CRS** | **EPSG:4326** (WGS-84 Geographic Lat/Lon) | Universal raster exchange format and Leaflet projection alignment |
| **Projected Metric CRS**| **EPSG:32645** (WGS 84 / UTM Zone 45N) | True metric slope computation (`dz/dx, dz/dy`) without longitudinal distortion |
| **NoData Value** | `-9999` (Preserved Intact) | Strictly avoids zero-filling ocean/unmeasured voids as false floodplains |

> [!IMPORTANT]
> All distance computations along the 2D cross-section transect calculate true spherical distances using the **Haversine Geodesic segment integration**, ensuring zero planar projection distortion across high-latitude mountain spans.

---

## 3. Core Processing Pipeline

### 3.1 Tile Ingestion & Integrity Validation (`src/preprocessing/`)
1. **Tile Scan**: Validates the 9 contiguous 1°×1° SRTM tiles (`N26E087` to `N28E089`) in `data/raw/srtm/downloaded_tiles/`.
2. **Duplicate Sanitization**: Skips artifact duplicates (e.g. `(1).hgt` or duplicate naming).
3. **NoData Guard**: Asserts that internal voids are flagged with `-9999` rather than clipped or filled with zero.

### 3.2 Mosaic & Metric Slope Synthesis (`src/terrain_analysis/`)
Slope is computed directly using **Horn's 8-neighbor second-order central difference algorithm**:

$$\frac{\partial z}{\partial x} = \frac{(z_{++} + 2z_{+0} + z_{+-}) - (z_{-+} + 2z_{-0} + z_{--})}{8 \cdot \Delta x}$$

$$\frac{\partial z}{\partial y} = \frac{(z_{++} + 2z_{0+} + z_{-+}) - (z_{+-} + 2z_{0-} + z_{--})}{8 \cdot \Delta y}$$

$$\text{Slope}_{\text{degrees}} = \arctan\left(\sqrt{\left(\frac{\partial z}{\partial x}\right)^2 + \left(\frac{\partial z}{\partial y}\right)^2}\right) \times \frac{180}{\pi}$$

- **High-Runoff Hazard Mask**: Cells where $\text{Slope} \ge 25^\circ$ are categorized as landslide and rapid flash-flood runoff hazard zones.
- **Helipad / Evacuation Refuge (HLZ) Pockets**: Cells where $\text{Elevation} > 150\,\text{m}$ and $\text{Slope} < 3.0^\circ$ are classified as flat high-ground evacuation refugia.

---

## 4. Dual-Path Raster Backend Architecture

To ensure total deployment reliability across varied operating systems (including strict Windows Defender Application Control / WDAC environments that block unsigned Cython `.pyd` dynamic libraries like `rasterio._transform`), BHOOMI implements a transparent **Dual-Path Fallback Raster Architecture**:

```mermaid
flowchart LR
    Request["Raster Data Request (x, y) / Bounds"] --> TryGDAL{"Attempt Rasterio / GDAL Binding"}
    TryGDAL -->|Available & Signed| GDAL["C-Optimized Rasterio Reader (rasterio.open)"]
    TryGDAL -->|Blocked by WDAC / Missing DLL| Fallback["Pure-Python PIL Fallback Reader (_PILRasterSource)"]
    GDAL --> UnifiedOutput["Unified NumPy Float32 / Int16 Array"]
    Fallback --> UnifiedOutput
```

1. **Primary Path (`Rasterio` / GDAL)**: Highly optimized C/C++ memory-mapped windowed raster reading.
2. **Secondary Path (`_PILRasterSource`)**: Pure-Python TIFF tag parser using `PIL.Image` and affine geotransform math (`ModelTiepointTag` and `ModelPixelScaleTag`). Produces identical array coordinates with zero external C-binary dependencies.

---

## 5. 4-Screen Split Leaflet Synchronization Engine

The visualization interface ([`src/visualization/static/index.html`](src/visualization/static/index.html)) provides an interactive **4-Screen Command Grid** (`2×2` full viewport `100vh`):

```
┌──────────────────────────────────────────────┬──────────────────────────────────────────────┐
│ SCREEN 1: 1. NORMAL BASELINE (+0m)           │ SCREEN 2: 2. DURING MONSOON (+6m)            │
│ • Natural dry river channel                  │ • Lateral inundation of Terai plains         │
│ • HLZ Safe High-Ground Flat Pockets          │ • Steep slope hazard flash-runoff (≥25°)     │
│ • Fixed Datum Telemetry: 0.0 km² (0.0%)      │ • Submerged Area Telemetry                   │
├──────────────────────────────────────────────┼──────────────────────────────────────────────┤
│ SCREEN 3: 3. SEVERE FLOODED (+18m)           │ SCREEN 4: 4. ANALYZE YOURSELF (SANDBOX)      │
│ • Gorge bottleneck severance (Sevoke, Rangpo)│ • User Water-Level Rise Slider (0m to +30m)  │
│ • Extensive low-lying plain loss             │ • Play / Pause Surge Simulation (1x/2x)      │
│ • Submerged Area Telemetry                   │ • 📐 2D Cross-Section Transect Engine        │
│                                              │ • 📋 Dynamic Local Sub-Sector Isolation      │
└──────────────────────────────────────────────┴──────────────────────────────────────────────┘
```

### 5.1 Lockstep Pan/Zoom Event Loop Mitigation
Leaflet's native `move` and `zoom` events naturally trigger recursive feedback loops when binding multiple map instances together. BHOOMI eliminates recursion via an atomic lockstep flag:

```javascript
let isSyncing = false;
let syncMapsEnabled = true;

function attachMapSync(sourceMap, sourceIdx) {
  sourceMap.on('move', () => {
    if (!syncMapsEnabled || isSyncing) return;
    isSyncing = true;
    const center = sourceMap.getCenter();
    const zoom = sourceMap.getZoom();
    for (let j = 0; j < 4; j++) {
      if (j !== sourceIdx && maps[j]) {
        maps[j].setView(center, zoom, { animate: false });
      }
    }
    isSyncing = false;
  });
}
```

### 5.2 Expand-to-Fullscreen & Size Invalidation
Clicking any panel's **`⛶ Expand`** button (or pressing keys **`1`**, **`2`**, **`3`**, **`4`**) smoothly expands that specific panel to **100% full screen** (`grid-column: 1 / -1; grid-row: 1 / -1;`), hiding the other three panels. Leaflet tiles are re-rendered crisp and sharp via a targeted `map.invalidateSize()` call. Pressing **`Esc`** or clicking **`⊞ Back to 4-Grid`** immediately restores the 2×2 tactical comparison view.

---

## 6. Downstream Integration Interface

BHOOMI is strictly scoped as a **terrain intelligence foundation**. It explicitly decouples pure topography from dynamic flood forecasting and power grid monitoring:

```mermaid
sequenceDiagram
    autonumber
    actor Officer as Tactical Commander / Judge
    participant Bhoomi as BHOOMI Terrain Core
    participant Andhera as ANDHERA RADAR (Downstream)
    participant FloodWatch as FLOODWATCH AI (Downstream)

    Officer->>Bhoomi: Query Coordinate / Settlement (e.g. Rangpo)
    Bhoomi-->>Officer: Return 30m Elev (330m), Slope (21°), Relief (38m)
    Bhoomi-->>Officer: Local Sub-Sector Isolation Order (1st -> 9th)
    Bhoomi->>Andhera: Emit Flag: isolation_prediction = "isolated_likely"
    Note over Andhera: Overlays Night-Light VIIRS & Substation Grid Outage
    Bhoomi->>FloodWatch: Emit RFC-7946 GeoJSON FeatureCollection
    Note over FloodWatch: Ingests Rainfall Doppler Radar + Road Network Routing
```

- **Output Flags**:
  - `"isolated_likely"`: Water rise encroaches valley floor relief or steep gorge cutoff occurs.
  - `"terrain_safe"`: Elevated ridge core / flat plateau above flood clearance line.
- **Scientific Honesty Guarantee**: Every simulation output is explicitly branded:
  `DEM Water-Level Rise Sensitivity (Elevation-Only Simulation)`
  stating that full flood prediction requires dynamic precipitation, river discharge models, and road network routing.

---

## 7. Security, Privacy & Handover Hygiene

1. **Zero Secret Leakage**: No hardcoded API keys, tokens, Earthdata credentials, or personal emails exist in the codebase.
2. **Path Portability**: All internal path resolutions rely on relative paths (`config.py` resolving via `Path(__file__).resolve().parent`).
3. **Cache & Bytecode Exclusion**: Local execution artifacts (`venv/`, `__pycache__/`, `.pytest_cache/`) are ignored by `.gitignore` to guarantee clean transfers.
