# BHOOMI — Data Sources, Preprocessing Methodology & Scientific Integrity

**Study Corridor**: Teesta River Basin & Trans-Himalayan Corridor (Sikkim to North Bengal)  
**Spatial Bounds**: `26.10° N – 28.10° N`, `87.70° E – 89.10° E` (`EPSG:4326`)  
**Pipeline Module**: `BHOOMI` Terrain & Elevation Intelligence System

---

## 1. Primary Elevation Dataset: NASA / USGS SRTM 1 Arc-Second Global

### 1.1 Dataset Characteristics
The elevation baseline for `BHOOMI` is derived from the **Shuttle Radar Topography Mission (SRTM) Version 3.0 (SRTM Plus / SRTMGL1)**, collected in February 2000 aboard the Space Shuttle *Endeavour* and distributed by the NASA Earth Science Data Systems and the United States Geological Survey (USGS).

- **Sensor Type**: C-band Spaceborne Imaging Radar (SIR-C) interferometric synthetic aperture radar (InSAR).
- **Spatial Resolution**: 1 arc-second ($\approx 1/3600^\circ$), translating to approximately **$30.8\text{ m}$** nominal ground sampling distance at latitude $27^\circ\text{ N}$.
- **Horizontal Datum**: World Geodetic System 1984 (WGS 84), `EPSG:4326`.
- **Vertical Datum**: Earth Gravitational Model 1996 (EGM96) geoid. Elevations represent orthometric heights above mean sea level in **metres**.
- **Void Filling & Quality**: Version 3.0 incorporates void filling from auxiliary datasets including ASTER GDEM 2, USGS NED, and airborne LIDAR over difficult mountainous terrain, minimizing radar shadow voids in high Himalayan gorges.
- **Native NoData Sentinel**: `-32767` or `-32768` (16-bit signed integer format).

### 1.2 Tiles Utilized for the Teesta Corridor
A 9-tile grid ($3 \times 3$) completely envelopes the study corridor from the North Bengal plains (Jalpaiguri, Cooch Behar, Siliguri) through the Darjeeling–Kalimpong foothills up to the high glacial peaks of Sikkim (Kangchenjunga, Chungthang, Lachen, Lachung):

| Tile Key | Filename in `downloaded_tiles/` | Coverage Latitude | Coverage Longitude | Min Elev (m) | Max Elev (m) |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `n26_e087` | `n26_e087_1arc_v3.tif` | $26^\circ\text{N} - 27^\circ\text{N}$ | $87^\circ\text{E} - 88^\circ\text{E}$ | $25\text{ m}$ | $2,400\text{ m}$ |
| `n26_e088` | `n26_e088_1arc_v3.tif` | $26^\circ\text{N} - 27^\circ\text{N}$ | $88^\circ\text{E} - 89^\circ\text{E}$ | $31\text{ m}$ | $2,613\text{ m}$ |
| `n26_e089` | `n26_e089_1arc_v3.tif` | $26^\circ\text{N} - 27^\circ\text{N}$ | $89^\circ\text{E} - 90^\circ\text{E}$ | $-19\text{ m}$ | $4,068\text{ m}$ |
| `n27_e087` | `n27_e087_1arc_v3 (1).tif` | $27^\circ\text{N} - 28^\circ\text{N}$ | $87^\circ\text{E} - 88^\circ\text{E}$ | $176\text{ m}$ | $7,270\text{ m}$ |
| `n27_e088` | `n27_e088_1arc_v3.tif` | $27^\circ\text{N} - 28^\circ\text{N}$ | $88^\circ\text{E} - 89^\circ\text{E}$ | $182\text{ m}$ | $8,252\text{ m}$ |
| `n27_e089` | `n27_e089_1arc_v3 (1).tif` | $27^\circ\text{N} - 28^\circ\text{N}$ | $89^\circ\text{E} - 90^\circ\text{E}$ | $439\text{ m}$ | $6,805\text{ m}$ |
| `n28_e087` | `n28_e087_1arc_v3.tif` | $28^\circ\text{N} - 29^\circ\text{N}$ | $87^\circ\text{E} - 88^\circ\text{E}$ | $3,130\text{ m}$ | $6,768\text{ m}$ |
| `n28_e088` | `n28_e088_1arc_v3.tif` | $28^\circ\text{N} - 29^\circ\text{N}$ | $88^\circ\text{E} - 89^\circ\text{E}$ | $4,002\text{ m}$ | $6,783\text{ m}$ |
| `n28_e089` | `n28_e089_1arc_v3.tif` | $28^\circ\text{N} - 29^\circ\text{N}$ | $89^\circ\text{E} - 90^\circ\text{E}$ | $3,228\text{ m}$ | $7,100\text{ m}$ |

> [!NOTE]
> **Raw Tile Deduplication**: Browser downloads often append index suffixes (e.g., `n26_e088_1arc_v3 (1).tif`). `inspect_tiles.py` identifies spatial tile keys using regular expressions, deterministically binds the primary canonical file, and skips duplicates cleanly while leaving the immutable `downloaded_tiles/` folder untouched.

---

## 2. Preprocessing & Mosaicing Pipeline

### 2.1 Seamless Mosaicing
The 9 unique tiles are merged using `rasterio.merge.merge` with nearest-neighbour resampling, preserving raw elevation readings without interpolative smoothing along tile boundaries.

### 2.2 Precise Study Corridor Cropping
The merged raster is clipped to the exact bounding box:
$$\text{West: } 87.70^\circ\text{E}, \quad \text{South: } 26.10^\circ\text{N}, \quad \text{East: } 89.10^\circ\text{E}, \quad \text{North: } 28.10^\circ\text{N}$$
This generates a grid of **$5,040\text{ columns} \times 7,200\text{ rows}$** ($36,288,000\text{ pixels}$).

### 2.3 Safe NoData Preservation
- **Why zero-substitution is prohibited**: In coastal and river delta environments, $0.0\text{ m}$ represents mean sea level. In North Bengal, elevations descend to $31\text{ m}$. Silently filling voids with zero creates artificial false depressions and subterranean sinks that distort hydrological flow routing.
- **Sentinel enforcement**: All missing, radar shadow, or water-mask void pixels are strictly tagged with the standard SRTM sentinel **`-32767.0`**.
- **Compression**: The output is serialized as an LZW-compressed Cloud-Optimized GeoTIFF with horizontal differencing (`predictor=2`) and $256 \times 256$ block tiling to `data/output/teesta_elevation.tif`.

---

## 3. Coordinate Systems & Accurate Slope Computation

### 3.1 The "Unprojected Slope" Fallacy
A frequent error in amateur GIS workflows is calculating slope gradients directly on unprojected geographic coordinates (`EPSG:4326`).
- In geographic coordinates, horizontal units are in **degrees**, whereas elevation is in **metres**.
- At latitude $27^\circ\text{N}$:
  $$1^\circ \text{ latitude} \approx 110.8\text{ km} = 110,800\text{ m}$$
  $$1^\circ \text{ longitude} \approx 111.32 \times \cos(27^\circ) \approx 99.2\text{ km} = 99,200\text{ m}$$
- Computing $\Delta z / \Delta x$ directly divides elevation in metres by degrees, causing a distortion of $\approx 100,000 \times$, while failing to account for the meridional convergence where $dx \neq dy$.

### 3.2 The BHOOMI Projection Solution
To guarantee physical fidelity:
1. **Metric Reprojection**: `teesta_elevation.tif` is reprojected into **`EPSG:32645` (WGS 84 / UTM Zone 45N)**, where coordinate units are true conformal metres ($dx = 30.0\text{ m}$, $dy = 30.0\text{ m}$).
2. **Horn's 8-Neighbour Gradient Kernel**: Slope is calculated using Horn's algorithm:
   $$\left[\frac{\partial z}{\partial x}\right] = \frac{(z_{NW} + 2z_W + z_{SW}) - (z_{NE} + 2z_E + z_{SE})}{8 \cdot dx}$$
   $$\left[\frac{\partial z}{\partial y}\right] = \frac{(z_{SW} + 2z_S + z_{SE}) - (z_{NW} + 2z_N + z_{NE})}{8 \cdot dy}$$
   $$\text{Slope}_{\text{deg}} = \arctan\left(\sqrt{\left(\frac{\partial z}{\partial x}\right)^2 + \left(\frac{\partial z}{\partial y}\right)^2}\right) \times \frac{180^\circ}{\pi}$$
3. **Aligned Grid Reprojection**: The resulting slope is reprojected back to the exact `EPSG:4326` grid ($5040 \times 7200$) with nearest/bilinear interpolation, ensuring cell-for-cell alignment with `teesta_elevation.tif`.

---

## 4. Topographic Stratification & Corridor Findings

Analysis across the $28,627.61\text{ km}^2$ valid land corridor reveals extreme topographic diversity:

```
[North Sikkim Alpine (>2000m, >25°)]  --> Glacial lakes, GLOF risk, rockfalls
          |
[Teesta Gorge / Mid-hills (600m-2000m)] --> High-velocity runoff, road-cut landslides
          |
[Foothills / Terai (150m-600m)]       --> Alluvial fans, flash flood debouchment
          |
[North Bengal Plains (<150m, <3°)]    --> Slow-draining meanders, prolonged inundation
```

### 4.1 Elevation Distribution
- **Low-lying Plains ($< 150\text{ m}$)**: $10,199.28\text{ km}^2$ ($35.63\%$)
- **Foothills / Terai ($150\text{ m} - 600\text{ m}$)**: $2,461.50\text{ km}^2$ ($8.60\%$)
- **Mid-hills ($600\text{ m} - 2,000\text{ m}$)**: $5,090.97\text{ km}^2$ ($17.78\%$)
- **High Himalayan Alpine ($> 2,000\text{ m}$)**: $10,875.86\text{ km}^2$ ($37.99\%$)

### 4.2 Slope Regimes
- **Flat / Floodplain ($< 3^\circ$)**: $10,174.93\text{ km}^2$ ($35.54\%$)
- **Gentle Slopes ($3^\circ - 10^\circ$)**: $3,313.58\text{ km}^2$ ($11.57\%$)
- **Moderate Slopes ($10^\circ - 25^\circ$)**: $6,738.50\text{ km}^2$ ($23.54\%$)
- **Steep / Landslide-Prone ($> 25^\circ$)**: $8,400.60\text{ km}^2$ ($29.34\%$)

### 4.3 Vulnerability Indicators
- **High Inundation Susceptibility ($< 150\text{ m}$ and $< 3^\circ$)**: $8,999.89\text{ km}^2$ ($31.44\%$). Characterized by slow water drainage, meandering river channels, and high population densities in Jalpaiguri and Siliguri rural subdivisions.
- **Landslide & Isolation Risk Zone ($\ge 600\text{ m}$ and $\ge 25^\circ$)**: $8,074.13\text{ km}^2$ ($28.20\%$). Characterized by deep river incisions, active debris slopes along National Highway 10, and high susceptibility to road severance during cloudbursts and Glacial Lake Outburst Floods (GLOFs).

---

## 5. Scientific Limitations & Boundaries of Responsibility

> [!CAUTION]
> **CRITICAL SCIENTIFIC INTEGRITY STATEMENT**:  
> `BHOOMI` is strictly a **terrain intelligence module** providing static and morphological elevation metrics.  
> **Elevation alone DOES NOT predict flood occurrence or settlement isolation.**

Accurate flood modeling and rescue routing require coupling `BHOOMI` with independent data layers:
1. **Hydrometeorological Inputs**: Rainfall intensity (IMD Doppler radar / GPM IMERG), antecedent soil moisture, and upstream catchment discharge.
2. **Hydraulic Geometry & Bathymetry**: River cross-sections, embankment breaches, dam gate operations (e.g., Teesta III Chungthang, Teesta V, Gajoldoba barrage).
3. **Dynamic Water Masking**: Satellite Synthetic Aperture Radar (SAR) imagery produced by `ANDHERA RADAR` (Sentinel-1 C-band SAR) to observe actual surface water extents through cloud cover.
4. **Transport & Network Graphs**: Road connectivity graphs, bridge integrity statuses, and community asset databases handled by `FLOODWATCH AI Priority Engine` to calculate actual population isolation.

`BHOOMI` provides the authoritative spatial and topographic foundation upon which these upstream and downstream systems build.
