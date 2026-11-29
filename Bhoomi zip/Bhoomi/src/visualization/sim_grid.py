"""
BHOOMI Simulation Grid Engine
Phase 5: Interactive Web Simulation Data Precomputation & Caching

Downsamples Teesta corridor elevation and slope rasters to a web-optimized
504x720 grid (10x reduction from 5040x7200, ~308m cell size), calculates
Height Above Nearest Drainage (HAND) / Local Valley Floor proxy, and
caches the result to data/processed/sim_cache.npz for instant startup.
"""

from __future__ import annotations
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Any, Tuple

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import numpy as np
from scipy.ndimage import minimum_filter
try:
    import rasterio
except (ImportError, Exception):
    rasterio = None

from config import DATA_OUTPUT_DIR, PROCESSED_DEM_DIR, configure_logging

logger = configure_logging()

ELEVATION_FILE = DATA_OUTPUT_DIR / "teesta_elevation.tif"
SLOPE_FILE = DATA_OUTPUT_DIR / "slope.tif"
CACHE_FILE = PROCESSED_DEM_DIR / "sim_cache.npz"

# Study corridor bounding box in WGS 84
CORRIDOR_BBOX = {
    "west_lon": 87.70,
    "south_lat": 26.10,
    "east_lon": 89.10,
    "north_lat": 28.10,
}

# Key Teesta corridor landmarks for tactical disaster rescue reference
TEESTA_LANDMARKS = [
    {
        "id": "jalpaiguri",
        "name": "Jalpaiguri Plains",
        "short_name": "Jalpaiguri",
        "lat": 26.5400,
        "lon": 88.7200,
        "role": "Lower Floodplain / District HQ",
        "expected_elev_m": 85,
    },
    {
        "id": "siliguri",
        "name": "Siliguri",
        "short_name": "Siliguri",
        "lat": 26.7271,
        "lon": 88.3953,
        "role": "Major Logistics Hub / Plain Gateway",
        "expected_elev_m": 120,
    },
    {
        "id": "sevoke",
        "name": "Sevoke Gorge",
        "short_name": "Sevoke",
        "lat": 26.8830,
        "lon": 88.4720,
        "role": "Teesta Gorge Entrance / NH-10 Chokepoint",
        "expected_elev_m": 180,
    },
    {
        "id": "bagrakote",
        "name": "Bagrakote",
        "short_name": "Bagrakote",
        "lat": 26.8850,
        "lon": 88.5650,
        "role": "Dooars Foothills / Alluvial Runoff Zone",
        "expected_elev_m": 220,
    },
    {
        "id": "teesta_bazar",
        "name": "Teesta Bazar",
        "short_name": "Teesta Bazar",
        "lat": 27.0650,
        "lon": 88.4280,
        "role": "River Confluence / Critical Bridge Crossing",
        "expected_elev_m": 205,
    },
    {
        "id": "kalimpong",
        "name": "Kalimpong Ridge",
        "short_name": "Kalimpong",
        "lat": 27.0594,
        "lon": 88.4695,
        "role": "Sub-Divisional Hill Station (Safe Ridge)",
        "expected_elev_m": 1250,
    },
    {
        "id": "rangpo",
        "name": "Rangpo",
        "short_name": "Rangpo",
        "lat": 27.1770,
        "lon": 88.5320,
        "role": "Sikkim Border Checkpost / River Confluence",
        "expected_elev_m": 320,
    },
    {
        "id": "singtam",
        "name": "Singtam",
        "short_name": "Singtam",
        "lat": 27.2340,
        "lon": 88.5010,
        "role": "Key Urban Riverfront / Flash Flood Vulnerable",
        "expected_elev_m": 360,
    },
    {
        "id": "gangtok",
        "name": "Gangtok",
        "short_name": "Gangtok",
        "lat": 27.3314,
        "lon": 88.6138,
        "role": "State Capital (Mountain Ridge HLZ Hub)",
        "expected_elev_m": 1650,
    },
    {
        "id": "mangan",
        "name": "Mangan",
        "short_name": "Mangan",
        "lat": 27.5080,
        "lon": 88.5340,
        "role": "North Sikkim District HQ",
        "expected_elev_m": 950,
    },
]

# Sector Bounding Boxes for Tactical Command Jump
TEESTA_SECTORS = [
    {
        "id": "full_corridor",
        "name": "Full Teesta Corridor",
        "short_name": "Full Corridor",
        "bounds": [[26.10, 87.70], [28.10, 89.10]],
    },
    {
        "id": "north_sikkim",
        "name": "North Sikkim / Mangan",
        "short_name": "North Sikkim",
        "bounds": [[27.40, 88.35], [28.05, 88.85]],
    },
    {
        "id": "gangtok_rangpo",
        "name": "Gangtok & Rangpo Gorge",
        "short_name": "Gangtok–Rangpo",
        "bounds": [[27.12, 88.45], [27.42, 88.72]],
    },
    {
        "id": "kalimpong_sevoke",
        "name": "Kalimpong & Sevoke",
        "short_name": "Sevoke–Kalimpong",
        "bounds": [[26.82, 88.35], [27.15, 88.60]],
    },
    {
        "id": "siliguri_jalpaiguri",
        "name": "Siliguri & Jalpaiguri Plains",
        "short_name": "Siliguri–Jalpaiguri",
        "bounds": [[26.40, 88.25], [26.85, 88.85]],
    },
]


def generate_or_load_sim_grid(
    elevation_path: Path = ELEVATION_FILE,
    slope_path: Path = SLOPE_FILE,
    cache_path: Path = CACHE_FILE,
    force_recompute: bool = False,
) -> Dict[str, Any]:
    """
    Generates or loads the cached 504x720 simulation grid.
    """
    if not force_recompute and cache_path.exists():
        try:
            logger.info(f"Loading simulation grid from cache: {cache_path}")
            data = np.load(cache_path, allow_pickle=True)
            return _package_grid_dict(
                elev=data["elevation"],
                slope=data["slope"],
                valley_diff=data["valley_diff"],
                valid_mask=data["valid_mask"],
            )
        except Exception as err:
            logger.warning(f"Failed to read cache {cache_path}: {err}. Recomputing...")

    if not elevation_path.exists() or not slope_path.exists():
        raise FileNotFoundError(
            f"Deliverable rasters missing. Checked {elevation_path} and {slope_path}"
        )

    logger.info("Computing 10x downsampled simulation grid (504x720) from full-res GeoTIFFs...")

    step = 10
    if rasterio is not None:
        try:
            with rasterio.open(elevation_path) as dem_src, rasterio.open(slope_path) as slope_src:
                dem_down = dem_src.read(1)[::step, ::step].astype(np.float32)
                slope_down = slope_src.read(1)[::step, ::step].astype(np.float32)
                dem_nodata = dem_src.nodata if dem_src.nodata is not None else -32767.0
                slope_nodata = slope_src.nodata if slope_src.nodata is not None else -32767.0
        except Exception as err:
            logger.warning(f"rasterio read failed ({err}), falling back to PIL GeoTIFF reader.")
            from PIL import Image
            with Image.open(elevation_path) as dem_img, Image.open(slope_path) as slope_img:
                dem_down = np.array(dem_img, dtype=np.float32)[::step, ::step]
                slope_down = np.array(slope_img, dtype=np.float32)[::step, ::step]
                dem_nodata = -32767.0
                slope_nodata = -32767.0
    else:
        logger.info("rasterio unavailable; using PIL GeoTIFF reader.")
        from PIL import Image
        with Image.open(elevation_path) as dem_img, Image.open(slope_path) as slope_img:
            dem_down = np.array(dem_img, dtype=np.float32)[::step, ::step]
            slope_down = np.array(slope_img, dtype=np.float32)[::step, ::step]
            dem_nodata = -32767.0
            slope_nodata = -32767.0

    valid_mask = (dem_down != dem_nodata) & (dem_down > -500.0) & (slope_down != slope_nodata) & ~np.isnan(dem_down)

    # -------------------------------------------------------------
    # Height Above Nearest Valley Floor (Hydrological HAND Proxy)
    # -------------------------------------------------------------
    # Local minimum filter across ~5km radius (17x17 window on 308m grid)
    # Represents local drainage channel / valley bottom elevation
    safe_dem = np.where(valid_mask, dem_down, 9999.0)
    local_valley_min = minimum_filter(safe_dem, size=15, mode="nearest")

    # Elevation difference above local drainage floor
    valley_diff = np.where(valid_mask, np.maximum(0.0, dem_down - local_valley_min), 9999.0)

    # Convert to compact integer types for cache and network transfer
    elev_int16 = np.where(valid_mask, np.round(dem_down).astype(np.int16), -32767)
    slope_uint8 = np.where(valid_mask, np.clip(np.round(slope_down), 0, 90).astype(np.uint8), 255)
    valley_diff_int16 = np.where(valid_mask, np.clip(np.round(valley_diff), 0, 9999).astype(np.int16), -32767)

    # Save compressed cache
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        cache_path,
        elevation=elev_int16,
        slope=slope_uint8,
        valley_diff=valley_diff_int16,
        valid_mask=valid_mask.astype(bool),
    )
    logger.info(f"Saved compressed simulation cache: {cache_path} ({cache_path.stat().st_size / 1024:.1f} KB)")

    return _package_grid_dict(
        elev=elev_int16,
        slope=slope_uint8,
        valley_diff=valley_diff_int16,
        valid_mask=valid_mask,
    )


def _package_grid_dict(
    elev: np.ndarray,
    slope: np.ndarray,
    valley_diff: np.ndarray,
    valid_mask: np.ndarray,
) -> Dict[str, Any]:
    """Prepares structured dictionary and computes landmark grid coordinates."""
    height, width = elev.shape

    # Map landmarks into downsampled (col, row) pixel indices
    west = CORRIDOR_BBOX["west_lon"]
    east = CORRIDOR_BBOX["east_lon"]
    south = CORRIDOR_BBOX["south_lat"]
    north = CORRIDOR_BBOX["north_lat"]

    d_lon = (east - west) / width
    d_lat = (north - south) / height

    landmarks_mapped = []
    for lm in TEESTA_LANDMARKS:
        col = int((lm["lon"] - west) / d_lon)
        row = int((north - lm["lat"]) / d_lat)
        col = max(0, min(width - 1, col))
        row = max(0, min(height - 1, row))

        actual_elev = int(elev[row, col]) if valid_mask[row, col] else lm["expected_elev_m"]
        actual_slope = int(slope[row, col]) if valid_mask[row, col] else 0

        landmarks_mapped.append({
            "id": lm["id"],
            "name": lm["name"],
            "short_name": lm.get("short_name", lm["name"]),
            "lat": lm["lat"],
            "lon": lm["lon"],
            "col": col,
            "row": row,
            "elevation_m": actual_elev,
            "slope_deg": actual_slope,
            "role": lm["role"],
        })

    # Pixel area in sq km for the 308m x 308m cell
    # Mean latitude is 27.1°
    R = 6371008.8
    d_lat_rad = (d_lat) * (np.pi / 180.0)
    d_lon_rad = (d_lon) * (np.pi / 180.0)
    mean_lat_rad = 27.1 * (np.pi / 180.0)
    cell_area_sq_km = float(((R**2) * np.cos(mean_lat_rad) * d_lat_rad * d_lon_rad) / 1e6)

    return {
        "grid_meta": {
            "width": width,
            "height": height,
            "total_cells": width * height,
            "crs": "EPSG:4326",
            "bounding_box": CORRIDOR_BBOX,
            "bounds_leaflet": [
                [CORRIDOR_BBOX["south_lat"], CORRIDOR_BBOX["west_lon"]],
                [CORRIDOR_BBOX["north_lat"], CORRIDOR_BBOX["east_lon"]],
            ],
            "cell_area_sq_km": round(cell_area_sq_km, 4),
            "total_valid_cells": int(np.sum(valid_mask)),
            "total_valid_area_sq_km": round(int(np.sum(valid_mask)) * cell_area_sq_km, 2),
        },
        "sectors": TEESTA_SECTORS,
        "landmarks": landmarks_mapped,
        "arrays": {
            # Flattened 1D lists for efficient JSON serialization and typed-array ingestion in JS
            "elevation": elev.ravel().tolist(),
            "slope": slope.ravel().tolist(),
            "valley_diff": valley_diff.ravel().tolist(),
        },
    }


if __name__ == "__main__":
    grid = generate_or_load_sim_grid(force_recompute=True)
    print("Simulation Grid generated successfully:")
    print("Dimensions:", grid["grid_meta"]["width"], "x", grid["grid_meta"]["height"])
    print("Landmarks mapped:", len(grid["landmarks"]))
    print("Total Valid Area:", grid["grid_meta"]["total_valid_area_sq_km"], "sq km")
