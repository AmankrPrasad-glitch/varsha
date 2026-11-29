"""
BHOOMI Terrain Analysis: Elevation Intelligence
Phase 1 Foundation / Phase 2 Preparation

Functions for elevation statistics extraction, profiling, and distribution metrics.
Preserves elevation units strictly in meters.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    import numpy as np
    import rasterio
except ImportError:
    np = None
    rasterio = None

from config import SRTM_DEFAULT_NODATA, configure_logging

logger = configure_logging()


def extract_elevation_summary(dem_path: Path) -> Dict[str, Any]:
    """Calculates elevation metrics (min, max, mean, std) from processed DEM.

    Missing/void values (-32768) are filtered out and NEVER substituted with zero.
    """
    dem_path = Path(dem_path)
    if not dem_path.exists():
        raise FileNotFoundError(f"DEM raster not found: {dem_path}")

    if rasterio is None or np is None:
        raise ImportError("rasterio and numpy are required for elevation analysis.")

    with rasterio.open(dem_path) as src:
        data = src.read(1)
        nodata = src.nodata if src.nodata is not None else SRTM_DEFAULT_NODATA

        mask = (data == nodata) | np.isnan(data)
        valid = data[~mask]

        if valid.size == 0:
            return {"error": "Raster contains no valid elevation pixels"}

        return {
            "min_elevation_m": round(float(np.min(valid)), 2),
            "max_elevation_m": round(float(np.max(valid)), 2),
            "mean_elevation_m": round(float(np.mean(valid)), 2),
            "std_elevation_m": round(float(np.std(valid)), 2),
            "valid_pixel_count": int(valid.size),
            "nodata_pixel_count": int(np.sum(mask)),
        }
