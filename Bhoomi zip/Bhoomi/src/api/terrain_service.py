"""
BHOOMI Core Raster Query Engine
Phase 5: Downstream Integration Service (ANDHERA RADAR & FLOODWATCH AI)

Provides sub-millisecond in-memory point sampling, local relief context,
topographic classification, and batch query endpoints.
Strictly reads deliverables from data/output/ and outputs/metadata/.
"""

from __future__ import annotations
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import numpy as np

try:
    import rasterio
    import rasterio.windows
except (ImportError, Exception):
    rasterio = None

from config import (
    BASE_DIR,
    DATA_OUTPUT_DIR,
    METADATA_OUTPUT_DIR,
    configure_logging,
)

logger = configure_logging()

ELEVATION_PATH = DATA_OUTPUT_DIR / "teesta_elevation.tif"
SLOPE_PATH = DATA_OUTPUT_DIR / "slope.tif"
METADATA_PATH = METADATA_OUTPUT_DIR / "terrain_metadata.json"

# Teesta River Corridor Study Bounds
TEESTA_BBOX = {
    "west_lon": 87.70,
    "south_lat": 26.10,
    "east_lon": 89.10,
    "north_lat": 28.10,
}


class OutOfBoundsCoordinateError(ValueError):
    """Raised when query coordinates fall outside the study corridor."""
    pass


class _PILRasterSource:
    """
    Lightweight, resilient pure-Python/Pillow fallback for reading GeoTIFF rasters
    when rasterio/GDAL C-extensions are blocked by Windows Application Control or Smart App Control.
    """
    def __init__(self, file_path: Path, nodata: float = -32767.0):
        from PIL import Image
        from affine import Affine

        self.file_path = Path(file_path)
        self._img = Image.open(self.file_path)
        self.width, self.height = self._img.size
        self.nodata = nodata

        scale = self._img.tag_v2.get(33550) if hasattr(self._img, "tag_v2") else None
        tiepoint = self._img.tag_v2.get(33922) if hasattr(self._img, "tag_v2") else None

        if scale and tiepoint:
            self.res_x = float(scale[0])
            self.res_y = float(scale[1])
            self.west = float(tiepoint[3])
            self.north = float(tiepoint[4])
        else:
            self.res_x = 1.0 / 3600.0
            self.res_y = 1.0 / 3600.0
            self.west = 87.70
            self.north = 28.10

        self.east = self.west + self.width * self.res_x
        self.south = self.north - self.height * self.res_y
        self.transform = Affine(self.res_x, 0.0, self.west, 0.0, -self.res_y, self.north)

        class _Bounds:
            def __init__(self, left, bottom, right, top):
                self.left = left
                self.bottom = bottom
                self.right = right
                self.top = top
            def __iter__(self):
                return iter((self.left, self.bottom, self.right, self.top))
            def __repr__(self):
                return f"BoundingBox(left={self.left}, bottom={self.bottom}, right={self.right}, top={self.top})"
        self.bounds = _Bounds(self.west, self.south, self.east, self.north)

        class _CRS:
            def to_string(self):
                return "EPSG:4326"
            def __str__(self):
                return "EPSG:4326"
        self.crs = _CRS()
        self._array: Optional[np.ndarray] = None

    def read(self, band: int = 1, window: Any = None) -> np.ndarray:
        if self._array is None:
            self._array = np.array(self._img, dtype=np.float32)
        if window is not None:
            col_off = getattr(window, "col_off", window[0] if isinstance(window, (tuple, list)) else 0)
            row_off = getattr(window, "row_off", window[1] if isinstance(window, (tuple, list)) else 0)
            w = getattr(window, "width", window[2] if isinstance(window, (tuple, list)) else 1)
            h = getattr(window, "height", window[3] if isinstance(window, (tuple, list)) else 1)
            return self._array[int(row_off):int(row_off + h), int(col_off):int(col_off + w)]
        return self._array

    def index(self, lon: float, lat: float) -> Tuple[int, int]:
        col = int((lon - self.west) / self.res_x)
        row = int((self.north - lat) / self.res_y)
        row = max(0, min(self.height - 1, row))
        col = max(0, min(self.width - 1, col))
        return row, col

    def close(self):
        try:
            self._img.close()
        except Exception:
            pass


class TerrainQueryService:
    """
    Singleton-style service that loads and caches Teesta corridor elevation,
    slope rasters, and metadata for fast geospatial querying.
    """

    def __init__(
        self,
        elevation_path: Path = ELEVATION_PATH,
        slope_path: Path = SLOPE_PATH,
        metadata_path: Path = METADATA_PATH,
        preload_arrays: bool = True,
    ):
        self.elevation_path = Path(elevation_path)
        self.slope_path = Path(slope_path)
        self.metadata_path = Path(metadata_path)

        if not self.elevation_path.exists():
            raise FileNotFoundError(f"Elevation deliverable not found: {self.elevation_path}")
        if not self.slope_path.exists():
            raise FileNotFoundError(f"Slope deliverable not found: {self.slope_path}")

        # Load metadata
        self.metadata: Dict[str, Any] = {}
        if self.metadata_path.exists():
            with open(self.metadata_path, "r", encoding="utf-8") as f:
                self.metadata = json.load(f)

        # Open raster datasets (with automatic PIL fallback if rasterio blocked)
        if rasterio is not None:
            try:
                self.dem_src = rasterio.open(self.elevation_path)
                self.slope_src = rasterio.open(self.slope_path)
                self.width = self.dem_src.width
                self.height = self.dem_src.height
                self.crs = self.dem_src.crs.to_string()
                self.transform = self.dem_src.transform
                self.nodata = self.dem_src.nodata if self.dem_src.nodata is not None else -32767.0
                self.bounds = self.dem_src.bounds
            except (ImportError, Exception) as err:
                logger.warning(f"rasterio open failed ({err}); using PIL fallback.")
                self.dem_src = _PILRasterSource(self.elevation_path)
                self.slope_src = _PILRasterSource(self.slope_path)
                self.width = self.dem_src.width
                self.height = self.dem_src.height
                self.crs = str(self.dem_src.crs)
                self.transform = self.dem_src.transform
                self.nodata = self.dem_src.nodata
                self.bounds = self.dem_src.bounds
        else:
            logger.info("rasterio unavailable; using PIL GeoTIFF reader.")
            self.dem_src = _PILRasterSource(self.elevation_path)
            self.slope_src = _PILRasterSource(self.slope_path)
            self.width = self.dem_src.width
            self.height = self.dem_src.height
            self.crs = str(self.dem_src.crs)
            self.transform = self.dem_src.transform
            self.nodata = self.dem_src.nodata
            self.bounds = self.dem_src.bounds

        # Preload arrays for sub-millisecond memory lookups
        self.dem_array: Optional[np.ndarray] = None
        self.slope_array: Optional[np.ndarray] = None
        self._cached_geojson: Optional[Dict[str, Any]] = None
        if preload_arrays:
            logger.info("Preloading Teesta elevation and slope rasters into memory...")
            self.dem_array = self.dem_src.read(1)
            self.slope_array = self.slope_src.read(1)
            logger.info(f"Loaded grids: {self.width}x{self.height} cells ({self.crs})")

    def validate_coordinates(self, lat: float, lon: float) -> None:
        """Ensures coordinate is strictly within the Teesta study bounding box."""
        if not (TEESTA_BBOX["south_lat"] <= lat <= TEESTA_BBOX["north_lat"] and
                TEESTA_BBOX["west_lon"] <= lon <= TEESTA_BBOX["east_lon"]):
            raise OutOfBoundsCoordinateError(
                f"Coordinates (lat: {lat}, lon: {lon}) fall outside the Teesta study corridor "
                f"[{TEESTA_BBOX['south_lat']}°N–{TEESTA_BBOX['north_lat']}°N, "
                f"{TEESTA_BBOX['west_lon']}°E–{TEESTA_BBOX['east_lon']}°E]."
            )

    @staticmethod
    def classify_elevation(elevation_m: float) -> str:
        """Classifies elevation into topographic zones."""
        if elevation_m < 150.0:
            return "Low-lying plains (< 150m)"
        elif elevation_m < 600.0:
            return "Foothills / Terai (150m - 600m)"
        elif elevation_m < 2000.0:
            return "Mid-hills (600m - 2000m)"
        else:
            return "High Himalayan alpine (> 2000m)"

    @staticmethod
    def classify_slope(slope_deg: float) -> str:
        """Classifies slope into terrain regimes."""
        if slope_deg < 3.0:
            return "Flat / Floodplain (< 3°)"
        elif slope_deg < 10.0:
            return "Gentle (3° - 10°)"
        elif slope_deg < 25.0:
            return "Moderate (10° - 25°)"
        else:
            return "Steep / Landslide-prone (> 25°)"

    def query_point(
        self,
        lat: float,
        lon: float,
        name: Optional[str] = None,
        local_window_radius: int = 8,
    ) -> Dict[str, Any]:
        """
        Samples elevation, slope, local relief, and classification flags for a single coordinate.

        Args:
            lat: Latitude in decimal degrees (EPSG:4326).
            lon: Longitude in decimal degrees (EPSG:4326).
            name: Optional label for the point.
            local_window_radius: Radius in pixels (~30m/pixel; radius 8 = ~500m diameter).

        Returns:
            Dictionary containing metrics, classifications, and terrain indicators.
        """
        self.validate_coordinates(lat, lon)

        # Coordinate to row/column index
        row, col = self.dem_src.index(lon, lat)

        # Clamp row/col within valid array boundaries
        row = max(0, min(self.height - 1, row))
        col = max(0, min(self.width - 1, col))

        # Sample values from memory array (or disk fallback)
        if self.dem_array is not None and self.slope_array is not None:
            elev_val = float(self.dem_array[row, col])
            slope_val = float(self.slope_array[row, col])
        else:
            if rasterio is not None and hasattr(rasterio, "windows"):
                w = rasterio.windows.Window(col, row, 1, 1)
            else:
                w = (col, row, 1, 1)
            elev_val = float(self.dem_src.read(1, window=w)[0, 0])
            slope_val = float(self.slope_src.read(1, window=w)[0, 0])

        is_nodata = (elev_val == self.nodata) or (slope_val == self.nodata) or np.isnan(elev_val) or np.isnan(slope_val)

        if is_nodata:
            return {
                "name": name,
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "valid": False,
                "message": "Sampled point is inside NoData or water void area.",
                "elevation_m": None,
                "slope_deg": None,
            }

        # Local window analysis (~500m context)
        r = local_window_radius
        r_min, r_max = max(0, row - r), min(self.height, row + r + 1)
        c_min, c_max = max(0, col - r), min(self.width, col + r + 1)

        if self.dem_array is not None:
            local_patch = self.dem_array[r_min:r_max, c_min:c_max]
        else:
            if rasterio is not None and hasattr(rasterio, "windows"):
                w_local = rasterio.windows.Window(c_min, r_min, c_max - c_min, r_max - r_min)
            else:
                w_local = (c_min, r_min, c_max - c_min, r_max - r_min)
            local_patch = self.dem_src.read(1, window=w_local)

        local_valid = (local_patch != self.nodata) & ~np.isnan(local_patch) & (local_patch > -500.0)

        if np.any(local_valid):
            local_valid_data = local_patch[local_valid]
            local_min_elev = float(np.min(local_valid_data))
            local_max_elev = float(np.max(local_valid_data))
            local_mean_elev = float(np.mean(local_valid_data))
            local_relief_diff = float(elev_val - local_mean_elev)
        else:
            local_min_elev = elev_val
            local_max_elev = elev_val
            local_mean_elev = elev_val
            local_relief_diff = 0.0

        # Morphological position indicator
        if local_relief_diff > 10.0:
            local_position = "Local ridge / promontory"
        elif local_relief_diff < -10.0:
            local_position = "Local depression / valley thalweg"
        else:
            local_position = "Uniform / rolling slope"

        elev_zone = self.classify_elevation(elev_val)
        slope_regime = self.classify_slope(slope_val)

        # Strategic terrain indicators for downstream platforms
        indicators = {
            "is_flat_high_ground": bool(elev_val > 150.0 and slope_val < 3.0),
            "is_steep_corridor": bool(slope_val >= 25.0),
            "is_low_lying_inundation_prone": bool(elev_val < 150.0 and slope_val < 3.0),
            "local_topographic_position": local_position,
        }

        return {
            "name": name,
            "latitude": round(lat, 6),
            "longitude": round(lon, 6),
            "grid_index": {"row": int(row), "column": int(col)},
            "valid": True,
            "elevation": {
                "value_m": round(elev_val, 1),
                "unit": "metres",
                "zone": elev_zone,
            },
            "slope": {
                "value_deg": round(slope_val, 2),
                "unit": "degrees",
                "regime": slope_regime,
            },
            "local_relief_context": {
                "window_pixels": f"{c_max - c_min}x{r_max - r_min}",
                "approx_diameter_m": int(local_window_radius * 2 * 30.8),
                "local_min_m": round(local_min_elev, 1),
                "local_max_m": round(local_max_elev, 1),
                "local_mean_m": round(local_mean_elev, 1),
                "difference_from_local_mean_m": round(local_relief_diff, 1),
            },
            "terrain_indicators": indicators,
        }

    def query_batch(self, points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Processes multiple coordinates and computes relative elevation profiles.
        """
        results: List[Dict[str, Any]] = []
        valid_elevations: Dict[str, float] = {}

        for idx, pt in enumerate(points):
            lat = pt.get("lat") or pt.get("latitude")
            lon = pt.get("lon") or pt.get("longitude")
            name = pt.get("name") or f"Point_{idx + 1}"

            if lat is None or lon is None:
                results.append({
                    "name": name,
                    "valid": False,
                    "error": "Missing 'lat' or 'lon' parameter.",
                })
                continue

            try:
                res = self.query_point(float(lat), float(lon), name=name)
                results.append(res)
                if res.get("valid") and res["elevation"]["value_m"] is not None:
                    valid_elevations[name] = res["elevation"]["value_m"]
            except OutOfBoundsCoordinateError as err:
                results.append({
                    "name": name,
                    "latitude": lat,
                    "longitude": lon,
                    "valid": False,
                    "error": str(err),
                })

        # Relative elevation analysis
        relative_analysis: Dict[str, Any] = {}
        if valid_elevations:
            lowest_name = min(valid_elevations, key=valid_elevations.get)
            highest_name = max(valid_elevations, key=valid_elevations.get)
            min_val = valid_elevations[lowest_name]
            max_val = valid_elevations[highest_name]

            deltas = {
                pt_name: round(elev - min_val, 1)
                for pt_name, elev in valid_elevations.items()
            }

            relative_analysis = {
                "lowest_point": {"name": lowest_name, "elevation_m": min_val},
                "highest_point": {"name": highest_name, "elevation_m": max_val},
                "elevation_span_m": round(max_val - min_val, 1),
                "relative_height_above_minimum_m": deltas,
            }

        return {
            "total_queried": len(points),
            "successful_queries": len(valid_elevations),
            "results": results,
            "relative_elevation_analysis": relative_analysis,
        }

    def compute_local_isolation_sequence(
        self,
        lat: float,
        lon: float,
        radius_km: float = 5.0,
        location_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Computes dynamic, real-time 9-sector local isolation susceptibility rankings
        in a 10km x 10km window (±radius_km) around any settlement or coordinate,
        evaluating 30m bare-earth elevation and metric slope directly.
        """
        self.validate_coordinates(lat, lon)

        # 1. Bounding box computation (clamped to TEESTA_BBOX)
        d_lat = radius_km / 111.139
        mean_lat_rad = np.radians(lat)
        d_lon = radius_km / (111.139 * np.cos(mean_lat_rad))

        south = max(TEESTA_BBOX["south_lat"], lat - d_lat)
        north = min(TEESTA_BBOX["north_lat"], lat + d_lat)
        west = max(TEESTA_BBOX["west_lon"], lon - d_lon)
        east = min(TEESTA_BBOX["east_lon"], lon + d_lon)

        # 2. Extract overall window from in-memory DEM
        r_top, c_left = self.dem_src.index(west, north)
        r_bottom, c_right = self.dem_src.index(east, south)

        r_start = max(0, min(r_top, r_bottom))
        r_end = min(self.height, max(r_top, r_bottom) + 1)
        c_start = max(0, min(c_left, c_right))
        c_end = min(self.width, max(c_left, c_right) + 1)

        dem_window = self.dem_array[r_start:r_end, c_start:c_end]
        valid_overall = (dem_window != self.nodata) & ~np.isnan(dem_window) & (dem_window > -500.0)

        if not np.any(valid_overall):
            local_thalweg = 0.0
        else:
            local_thalweg = float(np.percentile(dem_window[valid_overall], 5))

        # 3. Partition into 9 sub-sectors (3x3 grid)
        lat_step = (north - south) / 3.0
        lon_step = (east - west) / 3.0

        lat_0, lat_1, lat_2, lat_3 = south, south + lat_step, south + 2.0 * lat_step, north
        lon_0, lon_1, lon_2, lon_3 = west, west + lon_step, west + 2.0 * lon_step, east

        sub_defs = [
            ("NW", "North-West Sector (NW)", lat_2, lat_3, lon_0, lon_1),
            ("N",  "North Sector (N)",       lat_2, lat_3, lon_1, lon_2),
            ("NE", "North-East Sector (NE)", lat_2, lat_3, lon_2, lon_3),
            ("W",  "West Sector (W)",        lat_1, lat_2, lon_0, lon_1),
            ("C",  f"{location_name or 'Settlement'} Core (Center)", lat_1, lat_2, lon_1, lon_2),
            ("E",  "East Sector (E)",        lat_1, lat_2, lon_2, lon_3),
            ("SW", "South-West Sector (SW)", lat_0, lat_1, lon_0, lon_1),
            ("S",  "South Sector (S)",       lat_0, lat_1, lon_1, lon_2),
            ("SE", "South-East Sector (SE)", lat_0, lat_1, lon_2, lon_3),
        ]

        sectors_raw = []
        for code, sname, s_lat, n_lat, w_lon, e_lon in sub_defs:
            rt, cl = self.dem_src.index(w_lon, n_lat)
            rb, cr = self.dem_src.index(e_lon, s_lat)

            rs, re = max(0, min(rt, rb)), min(self.height, max(rt, rb) + 1)
            cs, ce = max(0, min(cl, cr)), min(self.width, max(cl, cr) + 1)

            e_patch = self.dem_array[rs:re, cs:ce]
            s_patch = self.slope_array[rs:re, cs:ce]

            val = (
                (e_patch != self.nodata)
                & ~np.isnan(e_patch)
                & (e_patch > -500.0)
                & (s_patch != self.nodata)
                & ~np.isnan(s_patch)
            )

            if not np.any(val):
                continue

            evals = e_patch[val]
            svals = s_patch[val]

            min_e = float(np.min(evals))
            mean_e = float(np.mean(evals))
            max_e = float(np.max(evals))
            p10_e = float(np.percentile(evals, 10))

            mean_s = float(np.mean(svals))
            steep_pct = float(np.mean(svals >= 25.0) * 100.0)
            hlz_pct = float(np.mean((evals > 150.0) & (svals < 3.0)) * 100.0)

            delta_h = max(0.2, p10_e - local_thalweg)

            if steep_pct >= 35.0:
                crit_rise_val = round(delta_h, 1)
                crit_rise_disp = "Slope Cutoff Risk"
                bhoomi_pred = "ISOLATED LIKELY"
                mechanism = (
                    f"Precipitous canyon flank ({steep_pct:.1f}% slopes ≥ 25°, mean {mean_s:.1f}°) — "
                    f"acute rockfall, debris chute, and roadway severance vulnerability."
                )
            elif delta_h <= 4.0 and mean_e < 250.0:
                crit_rise_val = round(delta_h, 1)
                crit_rise_disp = f"+{crit_rise_val:.1f}m"
                bhoomi_pred = "ISOLATED LIKELY"
                mechanism = (
                    f"Low-lying alluvial corridor (mean {mean_e:.0f}m, slope {mean_s:.1f}°) within +{delta_h:.1f}m of thalweg — "
                    f"early planar submergence and lateral channel inundation risk."
                )
            elif delta_h <= 10.0:
                crit_rise_val = round(delta_h, 1)
                crit_rise_disp = f"+{crit_rise_val:.1f}m"
                bhoomi_pred = "ISOLATED LIKELY"
                mechanism = (
                    f"Confined river terrace (+{delta_h:.1f}m above thalweg, slope {mean_s:.1f}°) — "
                    f"compromised during moderate surge levels with bottleneck flooding."
                )
            elif hlz_pct >= 10.0 or (mean_s < 5.0 and delta_h > 15.0):
                crit_rise_val = round(delta_h, 1)
                crit_rise_disp = f"+{crit_rise_val:.1f}m"
                bhoomi_pred = "TERRAIN SAFE"
                mechanism = (
                    f"Elevated flat terrace/plateau ({hlz_pct:.1f}% HLZ ground, mean {mean_e:.0f}m) — "
                    f"stable emergency refuge platform positioned safely above river surge."
                )
            else:
                crit_rise_val = round(delta_h, 1)
                crit_rise_disp = f"+{crit_rise_val:.1f}m"
                bhoomi_pred = "TERRAIN SAFE" if delta_h > 15.0 else "ISOLATED LIKELY"
                mechanism = (
                    f"Upland terrain (mean {mean_e:.0f}m, +{delta_h:.1f}m above thalweg) — "
                    f"topographically elevated buffer zone with low direct inundation exposure."
                )

            # Vulnerability score: smaller score = isolates earlier
            score = delta_h - (steep_pct * 0.2)

            sectors_raw.append({
                "code": code,
                "name": sname,
                "bounds": [[round(s_lat, 5), round(w_lon, 5)], [round(n_lat, 5), round(e_lon, 5)]],
                "elevation": {
                    "min_m": round(min_e, 1),
                    "mean_m": round(mean_e, 1),
                    "max_m": round(max_e, 1),
                    "p10_valley_floor_m": round(p10_e, 1),
                },
                "slope": {
                    "mean_deg": round(mean_s, 1),
                    "steep_area_pct": round(steep_pct, 1),
                },
                "susceptibility": {
                    "hlz_safe_pct": round(hlz_pct, 1),
                    "delta_above_thalweg_m": round(delta_h, 1),
                    "critical_water_rise_m": crit_rise_val,
                    "critical_water_rise_display": crit_rise_disp,
                },
                "bhoomi_prediction": bhoomi_pred,
                "isolation_mechanism": mechanism,
                "_score": score,
            })

        # Deterministic sorting 1st (Earliest) -> 9th (Safest Refuge)
        sectors_raw.sort(key=lambda x: x["_score"])

        STAGES = [
            "1st — Earliest",
            "2nd — Early",
            "3rd — High",
            "4th — Moderate-High",
            "5th — Intermediate",
            "6th — Moderate-Low",
            "7th — Conditional",
            "8th — Safe Buffer",
            "9th — Safest Refuge",
        ]

        sectors_final = []
        for idx, item in enumerate(sectors_raw):
            item["rank"] = idx + 1
            item["stage"] = STAGES[idx] if idx < len(STAGES) else f"{idx+1}th"
            del item["_score"]
            sectors_final.append(item)

        return {
            "target": {
                "name": location_name or f"Point ({lat:.4f}°N, {lon:.4f}°E)",
                "latitude": round(lat, 5),
                "longitude": round(lon, 5),
                "radius_km": radius_km,
                "local_thalweg_m": round(local_thalweg, 1),
                "window_bounds": [[round(south, 5), round(west, 5)], [round(north, 5), round(east, 5)]],
            },
            "sectors": sectors_final,
        }

    def sample_transect(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
        samples: int = 120,
    ) -> Dict[str, Any]:
        """
        Samples a 2D topographic cross-section transect between two coordinates.
        Computes cumulative distance, elevations, slopes, and summary relief metrics.
        """
        self.validate_coordinates(lat1, lon1)
        self.validate_coordinates(lat2, lon2)

        samples = max(10, min(500, int(samples)))

        # Great-circle / Haversine total distance
        r_earth = 6371.0  # km
        phi1 = np.radians(lat1)
        phi2 = np.radians(lat2)
        dphi = np.radians(lat2 - lat1)
        dlam = np.radians(lon2 - lon1)
        a = (
            np.sin(dphi / 2.0) ** 2
            + np.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2.0) ** 2
        )
        total_dist_km = float(2.0 * r_earth * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0))))

        lats = np.linspace(lat1, lat2, samples)
        lons = np.linspace(lon1, lon2, samples)

        # Pre-ensure raster arrays loaded
        if self.dem_array is None:
            self.dem_array = self.dem_src.read(1)
        if self.slope_array is None:
            self.slope_array = self.slope_src.read(1)

        points = []
        elev_list = []
        slope_list = []

        for i in range(samples):
            cur_lat = float(lats[i])
            cur_lon = float(lons[i])
            frac = i / float(samples - 1) if samples > 1 else 0.0
            dist_km = round(frac * total_dist_km, 3)

            r, c = self.dem_src.index(cur_lon, cur_lat)
            r = max(0, min(self.height - 1, r))
            c = max(0, min(self.width - 1, c))

            e_val = float(self.dem_array[r, c])
            s_val = float(self.slope_array[r, c])

            if e_val <= -9000.0 or np.isnan(e_val) or e_val == self.nodata:
                e_val = float(elev_list[-1]) if elev_list else 0.0
            if s_val < 0.0 or np.isnan(s_val) or s_val == self.nodata:
                s_val = float(slope_list[-1]) if slope_list else 0.0

            elev_list.append(e_val)
            slope_list.append(s_val)

            points.append({
                "index": i,
                "lat": round(cur_lat, 5),
                "lon": round(cur_lon, 5),
                "distance_km": dist_km,
                "elevation_m": round(e_val, 1),
                "slope_deg": round(s_val, 1),
            })

        min_e = round(float(np.min(elev_list)), 1)
        max_e = round(float(np.max(elev_list)), 1)
        mean_e = round(float(np.mean(elev_list)), 1)
        relief = round(float(max_e - min_e), 1)
        mean_s = round(float(np.mean(slope_list)), 1)
        max_s = round(float(np.max(slope_list)), 1)

        return {
            "transect_summary": {
                "start_point": {"lat": round(lat1, 5), "lon": round(lon1, 5)},
                "end_point": {"lat": round(lat2, 5), "lon": round(lon2, 5)},
                "total_distance_km": round(total_dist_km, 3),
                "samples_count": samples,
                "min_elevation_m": min_e,
                "max_elevation_m": max_e,
                "mean_elevation_m": mean_e,
                "relief_amplitude_m": relief,
                "thalweg_elevation_m": min_e,
                "mean_slope_deg": mean_s,
                "max_slope_deg": max_s,
            },
            "profile": points,
        }

    def export_settlements_geojson(self, refresh: bool = False) -> Dict[str, Any]:
        """
        Exports all 10 Teesta Corridor settlements as a standard RFC-7946 FeatureCollection GeoJSON.
        Caches result in-memory for sub-millisecond repeated serving.
        """
        if self._cached_geojson is not None and not refresh:
            return self._cached_geojson

        from src.visualization.sim_grid import TEESTA_LANDMARKS

        features = []
        for lm in TEESTA_LANDMARKS:
            lat = lm["lat"]
            lon = lm["lon"]
            name = lm["name"]

            pt = self.query_point(lat=lat, lon=lon, name=name)
            loc_iso = self.compute_local_isolation_sequence(lat=lat, lon=lon, radius_km=5.0, location_name=name)

            # Retrieve core center sector
            core_sector = next((s for s in loc_iso["sectors"] if s["code"] == "C"), loc_iso["sectors"][0])
            pred_raw = core_sector.get("bhoomi_prediction", "ISOLATED LIKELY").upper()
            pred_clean = "isolated_likely" if "ISOLATED" in pred_raw else "terrain_safe"

            l_relief = pt["local_relief_context"]
            local_relief_amp = round(float(l_relief["local_max_m"] - l_relief["local_min_m"]), 1)

            feature = {
                "type": "Feature",
                "id": lm["id"],
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(float(lon), 5), round(float(lat), 5)],
                },
                "properties": {
                    "id": lm["id"],
                    "name": name,
                    "short_name": lm.get("short_name", name),
                    "role": lm.get("role", ""),
                    "elevation_m": round(float(pt["elevation"]["value_m"]), 1),
                    "elevation_zone": pt["elevation"]["zone"],
                    "slope_deg": round(float(pt["slope"]["value_deg"]), 1),
                    "slope_regime": pt["slope"]["regime"],
                    "local_relief_m": local_relief_amp,
                    "local_thalweg_m": round(float(loc_iso["target"]["local_thalweg_m"]), 1),
                    "height_above_thalweg_m": round(float(core_sector["susceptibility"]["delta_above_thalweg_m"]), 1),
                    "critical_water_rise_display": core_sector["susceptibility"]["critical_water_rise_display"],
                    "local_isolation_rank": core_sector["rank"],
                    "isolation_stage": core_sector["stage"],
                    "bhoomi_prediction": pred_clean,
                    "isolation_mechanism": core_sector["isolation_mechanism"],
                    "source": "BHOOMI SRTM 30m Bare-Earth DEM & Metric Slope",
                    "crs": "EPSG:4326",
                },
            }
            features.append(feature)

        geojson_doc = {
            "type": "FeatureCollection",
            "name": "BHOOMI_Teesta_Corridor_Settlements",
            "crs": {
                "type": "name",
                "properties": {
                    "name": "urn:ogc:def:crs:OGC:1.3:CRS84",
                },
            },
            "metadata": {
                "module": "BHOOMI",
                "service": "Teesta Corridor Terrain Intelligence Export",
                "description": "Standard RFC-7946 GeoJSON containing SRTM 30m bare-earth elevation, metric slope, relief context, and terrain isolation classifications for key Teesta Corridor settlements.",
                "datum": "WGS84 (EPSG:4326)",
                "resolution": "SRTM 30-meter",
                "total_settlements": len(features),
                "generator": "BHOOMI Downstream Integration Gateway",
            },
            "features": features,
        }

        self._cached_geojson = geojson_doc
        return geojson_doc

    def get_service_status(self) -> Dict[str, Any]:
        """Returns health status, grid dimensions, CRS, and bounds."""
        return {
            "module": "BHOOMI",
            "service": "Terrain & Elevation Intelligence Service",
            "status": "healthy",
            "raster_grid": {
                "dimensions": {
                    "width_columns": self.width,
                    "height_rows": self.height,
                    "total_cells": self.width * self.height,
                },
                "crs": self.crs,
                "resolution": {
                    "x_deg": abs(float(self.transform.a)),
                    "y_deg": abs(float(self.transform.e)),
                    "nominal_ground_spacing": "~30.8m",
                },
                "bounding_box_wgs84": {
                    "west_lon": round(float(self.bounds.left), 4),
                    "south_lat": round(float(self.bounds.bottom), 4),
                    "east_lon": round(float(self.bounds.right), 4),
                    "north_lat": round(float(self.bounds.top), 4),
                },
            },
            "active_deliverables": {
                "elevation_raster": str(self.elevation_path.name),
                "slope_raster": str(self.slope_path.name),
                "metadata_record": str(self.metadata_path.name),
            },
        }

    def close(self):
        """Releases raster file handles cleanly."""
        if hasattr(self, "dem_src") and self.dem_src:
            self.dem_src.close()
        if hasattr(self, "slope_src") and self.slope_src:
            self.slope_src.close()


# Cached global singleton instance for FastAPI application
_service_instance: Optional[TerrainQueryService] = None


def get_terrain_service() -> TerrainQueryService:
    """Returns or initializes the global TerrainQueryService singleton."""
    global _service_instance
    if _service_instance is None:
        _service_instance = TerrainQueryService()
    return _service_instance
