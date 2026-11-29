# BHOOMI REST API Reference Specification
## Teesta River Basin Terrain & Elevation Intelligence Endpoints

**Base URL:** `http://127.0.0.1:8000`  
**OpenAPI / Swagger Docs:** `http://127.0.0.1:8000/docs`  
**Interactive ReDoc:** `http://127.0.0.1:8000/redoc`  
**Response Format:** `application/json` (unless serving HTML dashboard or GeoJSON file attachment)  

---

## Endpoint Summary Table

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the interactive 4-Screen Tactical Command Grid HTML UI |
| `GET` | `/simulator` | Alias route serving the 4-Screen Command Simulator |
| `GET` | `/health` | Service health, CRS, raster dimensions, and memory status |
| `GET` | `/simulation/grid` | Downsampled matrix (504×720), elevation/slope arrays, and landmarks |
| `GET` | `/terrain/point` | Single-point 30m elevation, metric slope, relief, and classification |
| `POST` | `/terrain/batch` | High-throughput batch coordinate query (up to 500 coordinates) |
| `GET` | `/terrain/metadata` | Detailed spatial metadata, geotransform, and physical bounds |
| `GET` | `/terrain/isolation-ranking` | Macro regional 5-zone isolation susceptibility order |
| `GET` | `/terrain/local-isolation` | Dynamic 9-sub-sector micro-isolation ranking around any coordinate |
| `GET` | `/terrain/transect` | 2D valley cross-section profile with 120-point elevation samples |
| `GET` | `/terrain/export-geojson` | RFC-7946 GeoJSON FeatureCollection export for downstream systems |

---

## 1. System & Simulator Endpoints

### 1.1 `GET /` & `GET /simulator`
Serves the dark-mode 4-Screen Tactical Command Simulator with lockstep Leaflet synchronization, transect analysis, and settlement inspection.
- **Headers Returned**:
  ```http
  Content-Type: text/html; charset=utf-8
  Cache-Control: no-cache, no-store, must-revalidate
  Pragma: no-cache
  Expires: 0
  ```
- **Status Codes**: `200 OK`, `404 Not Found` (if template missing).

---

### 1.2 `GET /health`
Returns system operational status, active raster metadata, bounding box coordinates, and GDAL/PIL driver information.

#### Response Example (`200 OK`):
```json
{
  "status": "healthy",
  "service": "BHOOMI Terrain Intelligence API",
  "version": "1.0.0",
  "raster_metadata": {
    "crs": "EPSG:4326",
    "width": 5040,
    "height": 7200,
    "bounds": {
      "left": 87.70,
      "bottom": 26.10,
      "right": 89.10,
      "top": 28.10
    },
    "elevation_min_m": 12.0,
    "elevation_max_m": 8586.0
  }
}
```

---

### 1.3 `GET /simulation/grid`
Returns the downsampled simulation grid ($504 \times 720$ cells, downsampled $10\times$ from full $5040 \times 7200$ rasters) formatted specifically for offscreen Canvas 2D raster generation in the browser.

#### Response Schema:
- `grid_meta`: Object containing `width`, `height`, `cell_area_sq_km`, `bounds_leaflet`.
- `sectors`: Array of 5 regional bounding boxes.
- `landmarks`: Array of 10 Teesta settlements with recorded elevations and coordinates.
- `arrays`:
  - `elevation`: Flattened array of elevation values (Int16, NoData = `-9999`).
  - `slope`: Flattened array of metric slope values (Float32).
  - `valley_diff`: Flattened array of difference above local valley floor (Float32).

---

## 2. Terrain Analysis Endpoints

### 2.1 `GET /terrain/point`
Samples exact 30m SRTM elevation and Horn's projected metric slope for any geographical coordinate within the Teesta Corridor.

#### Query Parameters:
| Parameter | Type | Required | Range | Description |
| :--- | :--- | :--- | :--- | :--- |
| `lat` | `float` | Yes | `26.10 – 28.10` | Latitude in WGS-84 decimal degrees |
| `lon` | `float` | Yes | `87.70 – 89.10` | Longitude in WGS-84 decimal degrees |

#### Request Example:
```http
GET /terrain/point?lat=26.7271&lon=88.3953
```

#### Response Example (`200 OK`):
```json
{
  "latitude": 26.7271,
  "longitude": 88.3953,
  "elevation_m": 118.0,
  "slope_deg": 1.1,
  "local_relief_m": 4.5,
  "valley_floor_m": 113.5,
  "zone_classification": "Terai Floodplain",
  "is_high_runoff_hazard": false,
  "is_safe_hlz_flats": false
}
```

#### Error Responses:
- `400 Bad Request`: Coordinate lies outside Teesta study bounds (`26.10°N–28.10°N, 87.70°E–89.10°E`).
- `422 Unprocessable Entity`: Missing required query parameter `lat` or `lon`.

---

### 2.2 `POST /terrain/batch`
High-speed bulk sampler for multiple points. Accepts up to 500 coordinates in a single JSON payload.

#### Request Body Example:
```json
[
  { "id": "pt-1", "lat": 26.5400, "lon": 88.7200 },
  { "id": "pt-2", "lat": 27.3314, "lon": 88.6138 }
]
```

#### Response Example (`200 OK`):
```json
{
  "total_queried": 2,
  "results": [
    {
      "id": "pt-1",
      "lat": 26.5400,
      "lon": 88.7200,
      "elevation_m": 85.0,
      "slope_deg": 0.8,
      "zone_classification": "Lower Alluvial Plain"
    },
    {
      "id": "pt-2",
      "lat": 27.3314,
      "lon": 88.6138,
      "elevation_m": 1650.0,
      "slope_deg": 14.8,
      "zone_classification": "Elevated Mountain Ridge"
    }
  ]
}
```

---

### 2.3 `GET /terrain/local-isolation`
Computes dynamic micro-sector isolation ranking across 9 sub-sectors around a target coordinate within a specified radius (default $5\,\text{km}$, yielding a $10\,\text{km} \times 10\,\text{km}$ sector).

#### Query Parameters:
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `lat` | `float` | Yes | — | Center latitude |
| `lon` | `float` | Yes | — | Center longitude |
| `radius_km` | `float` | No | `5.0` | Analysis radius ($1.0$ to $25.0\,\text{km}$) |
| `name` | `string` | No | `Target Location` | Human-readable settlement label |

#### Request Example:
```http
GET /terrain/local-isolation?lat=27.065&lon=88.428&name=Teesta%20Bazar&radius_km=5.0
```

#### Response Example (`200 OK`):
```json
{
  "location_name": "Teesta Bazar",
  "center": { "lat": 27.065, "lon": 88.428 },
  "radius_km": 5.0,
  "local_isolation_sequence": [
    {
      "isolation_rank": 1,
      "sector_id": "core",
      "sector_name": "Core (Center 1km)",
      "mean_elevation_m": 224.5,
      "mean_slope_deg": 18.2,
      "local_relief_m": 6.2,
      "critical_rise_m": 4.0,
      "bhoomi_prediction": "isolated_likely",
      "bounds": {
        "min_lat": 27.060, "max_lat": 27.070,
        "min_lon": 88.423, "max_lon": 88.433
      }
    },
    {
      "isolation_rank": 2,
      "sector_id": "south",
      "sector_name": "South Sector (S)",
      "mean_elevation_m": 280.0,
      "mean_slope_deg": 24.1,
      "local_relief_m": 12.0,
      "critical_rise_m": 7.5,
      "bhoomi_prediction": "isolated_likely",
      "bounds": {
        "min_lat": 27.020, "max_lat": 27.060,
        "min_lon": 88.410, "max_lon": 88.446
      }
    }
  ]
}
```

---

### 2.4 `GET /terrain/transect`
Computes an empirical 2D cross-section profile between Point A `(lat1, lon1)` and Point B `(lat2, lon2)`. Interpolates equidistant points, sampling true 30m elevation, slope, and thalweg depth.

#### Query Parameters:
| Parameter | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `lat1`, `lon1` | `float` | Yes | — | Starting point coordinates (A) |
| `lat2`, `lon2` | `float` | Yes | — | Ending point coordinates (B) |
| `samples` | `int` | No | `120` | Profile resolution ($20$ to $500$ points) |

#### Request Example:
```http
GET /terrain/transect?lat1=26.878&lon1=88.460&lat2=26.892&lon2=88.485&samples=120
```

#### Response Example (`200 OK`):
```json
{
  "transect_summary": {
    "total_distance_km": 2.85,
    "min_elevation_m": 194.0,
    "max_elevation_m": 612.0,
    "thalweg_elevation_m": 194.0,
    "relief_amplitude_m": 418.0,
    "mean_slope_deg": 22.4
  },
  "profile": [
    { "index": 0, "distance_km": 0.0, "lat": 26.878, "lon": 88.460, "elevation_m": 580.0, "slope_deg": 26.2 },
    { "index": 45, "distance_km": 1.12, "lat": 26.883, "lon": 88.471, "elevation_m": 194.0, "slope_deg": 2.1 },
    { "index": 119, "distance_km": 2.85, "lat": 26.892, "lon": 88.485, "elevation_m": 612.0, "slope_deg": 31.0 }
  ]
}
```

---

### 2.5 `GET /terrain/export-geojson`
Generates a standard **RFC-7946 GeoJSON `FeatureCollection`** containing all 10 major Teesta corridor settlements enriched with recorded SRTM elevation, slope, local relief, isolation rank, and downstream `bhoomi_prediction` determinations.

#### Headers Returned:
```http
Content-Type: application/geo+json
Content-Disposition: attachment; filename="bhoomi_teesta_settlements.geojson"
```

#### GeoJSON Feature Structure Example:
```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Point",
        "coordinates": [88.5320, 27.1770]
      },
      "properties": {
        "id": "rangpo",
        "name": "Rangpo",
        "elevation_m": 330.0,
        "slope_deg": 21.0,
        "local_relief_m": 38.0,
        "isolation_rank": 3,
        "critical_rise_m": 5.5,
        "bhoomi_prediction": "isolated_likely",
        "scientific_disclaimer": "DEM Water-Level Rise Sensitivity (Elevation-Only)"
      }
    }
  ]
}
```
