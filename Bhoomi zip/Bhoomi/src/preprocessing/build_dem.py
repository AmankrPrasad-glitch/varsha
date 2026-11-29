"""
BHOOMI DEM Preprocessing Module
Phase 1 & 2 Pipeline: Teesta River Corridor Elevation Construction

Functions:
- Merges valid SRTM 1-arc-second tiles covering Sikkim and North Bengal.
- Excludes duplicate files cleanly.
- Crops precisely to the Teesta Corridor study bounding box:
  West: 87.70° E | South: 26.10° N | East: 89.10° E | North: 28.10° N
- Preserves elevations in metres without corrupting zero-elevation/plain values.
- Exports compressed, tiled GeoTIFF to data/output/teesta_elevation.tif
  (with reference copy in data/processed/teesta_elevation.tif).
- Verifies output raster properties.
"""

from __future__ import annotations
import os
import sys
import tempfile
from pathlib import Path
from typing import Tuple, Dict, Any

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.crs import CRS
from rasterio.windows import from_bounds
from rasterio.enums import Resampling

from config import (
    RAW_SRTM_DIR,
    PROCESSED_DEM_DIR,
    DATA_OUTPUT_DIR,
    configure_logging,
)
from src.data_collection.inspect_tiles import inspect_all_tiles, TEESTA_BBOX

logger = configure_logging()

TARGET_NODATA = -32767.0
OUTPUT_ELEVATION_FILE = DATA_OUTPUT_DIR / "teesta_elevation.tif"
PROCESSED_REF_FILE = PROCESSED_DEM_DIR / "teesta_elevation.tif"


def build_teesta_dem(
    bbox: Dict[str, float] = TEESTA_BBOX,
    target_output: Path = OUTPUT_ELEVATION_FILE,
    processed_ref: Path = PROCESSED_REF_FILE,
) -> Path:
    """
    Executes the DEM building pipeline for the Teesta River corridor.
    """
    print("\n" + "=" * 80)
    print(" BHOOMI — BUILDING TEESTA CORRIDOR DIGITAL ELEVATION MODEL")
    print("=" * 80)

    # 1. Retrieve validated unique tiles
    active_tiles, _ = inspect_all_tiles()
    if len(active_tiles) < 9:
        raise ValueError(
            f"Expected at least 9 unique SRTM tiles for Teesta corridor, found {len(active_tiles)}"
        )

    tile_paths = list(active_tiles.values())
    print(f"\nMosaicing {len(tile_paths)} unique SRTM tiles...")

    # 2. Open input datasets safely
    src_datasets = [rasterio.open(p) for p in tile_paths]

    try:
        # Define target crop bounding box: (minx, miny, maxx, maxy)
        crop_bounds = (
            bbox["min_lon"],
            bbox["min_lat"],
            bbox["max_lon"],
            bbox["max_lat"],
        )

        print(f"Target study area bounding box: {crop_bounds}")

        # 3. Merge and crop in one unified operation with explicit bounds and nodata
        mosaic_arr, mosaic_transform = merge(
            src_datasets,
            bounds=crop_bounds,
            nodata=TARGET_NODATA,
            resampling=Resampling.nearest,
        )

        mosaic_data = mosaic_arr[0]  # First band (float/int elevation)
        height, width = mosaic_data.shape
        print(f"Merged & cropped raster dimensions: {width} x {height} pixels")

        # 4. Safe NoData preservation check
        # Do NOT replace missing values with zero!
        # Ensure values below -500 (other than NoData sentinel) are masked to sentinel
        invalid_mask = (mosaic_data < -500.0) | np.isnan(mosaic_data)
        mosaic_data[invalid_mask] = TARGET_NODATA

        # Check valid pixels
        valid_mask = mosaic_data != TARGET_NODATA
        valid_count = int(np.sum(valid_mask))
        total_pixels = mosaic_data.size
        nodata_count = total_pixels - valid_count
        nodata_ratio = (nodata_count / total_pixels) * 100.0

        min_elev = float(np.min(mosaic_data[valid_mask]))
        max_elev = float(np.max(mosaic_data[valid_mask]))
        mean_elev = float(np.mean(mosaic_data[valid_mask]))

        print(f"Valid pixels: {valid_count:,} / {total_pixels:,} (NoData ratio: {nodata_ratio:.3f}%)")
        print(f"Elevation range: {min_elev:.1f} m to {max_elev:.1f} m (Mean: {mean_elev:.1f} m)")

        # 5. Build GeoTIFF profile
        src_profile = src_datasets[0].profile.copy()
        out_profile = {
            "driver": "GTiff",
            "dtype": "float32",
            "nodata": TARGET_NODATA,
            "width": width,
            "height": height,
            "count": 1,
            "crs": CRS.from_epsg(4326),
            "transform": mosaic_transform,
            "compress": "lzw",
            "predictor": 2,
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
        }

        # 6. Save final deliverable to data/output/teesta_elevation.tif
        target_output.parent.mkdir(parents=True, exist_ok=True)
        print(f"\nWriting primary deliverable: {target_output.resolve()}")
        with rasterio.open(target_output, "w", **out_profile) as dst:
            dst.write(mosaic_data.astype(np.float32), 1)
            dst.update_tags(
                TITLE="BHOOMI Teesta River Corridor DEM",
                DESCRIPTION="Merged and cropped SRTM 1-arc-second Digital Elevation Model",
                ELEVATION_UNITS="metres",
                STUDY_AREA="Teesta River Corridor (Sikkim to North Bengal)",
                BBOX="87.70W, 26.10S, 89.10E, 28.10N",
                CRS="EPSG:4326",
            )

        # 7. Save reference copy in data/processed/teesta_elevation.tif
        processed_ref.parent.mkdir(parents=True, exist_ok=True)
        print(f"Writing reference copy: {processed_ref.resolve()}")
        with rasterio.open(processed_ref, "w", **out_profile) as dst:
            dst.write(mosaic_data.astype(np.float32), 1)
            dst.update_tags(
                TITLE="BHOOMI Teesta River Corridor DEM (Intermediate Reference)",
                ELEVATION_UNITS="metres",
            )

    finally:
        for ds in src_datasets:
            ds.close()

    # 8. Verification: Read back and assert integrity
    verify_teesta_dem(target_output)
    return target_output


def verify_teesta_dem(dem_path: Path = OUTPUT_ELEVATION_FILE) -> Dict[str, Any]:
    """
    Reads back the generated GeoTIFF and displays verification metrics.
    """
    print("\n" + "-" * 80)
    print(f" VERIFYING GENERATED DELIVERABLE: {dem_path.name}")
    print("-" * 80)

    if not dem_path.exists():
        raise FileNotFoundError(f"Expected deliverable not found: {dem_path}")

    with rasterio.open(dem_path) as src:
        width = src.width
        height = src.height
        crs = src.crs.to_string() if src.crs else "None"
        bounds = src.bounds
        res_x = abs(src.transform.a)
        res_y = abs(src.transform.e)
        nodata = src.nodata

        data = src.read(1)
        valid = (data != nodata) & ~np.isnan(data) & (data > -500.0)
        min_elev = float(np.min(data[valid]))
        max_elev = float(np.max(data[valid]))
        mean_elev = float(np.mean(data[valid]))
        nodata_pct = float(np.sum(~valid) / data.size * 100.0)

        print(f"  Raster File:      {dem_path.resolve()}")
        print(f"  Dimensions:       {width} cols x {height} rows (Total: {data.size:,} pixels)")
        print(f"  CRS:              {crs}")
        print(f"  Resolution:       {res_x:.7f}° x {res_y:.7f}° (~30.8 m pixel spacing)")
        print(f"  Bounding Box:     Left={bounds.left:.2f}°, Bottom={bounds.bottom:.2f}°, "
              f"Right={bounds.right:.2f}°, Top={bounds.top:.2f}°")
        print(f"  Elevation Min:    {min_elev:.1f} m (North Bengal plains)")
        print(f"  Elevation Max:    {max_elev:.1f} m (High Sikkim Himalayas)")
        print(f"  Elevation Mean:   {mean_elev:.1f} m")
        print(f"  NoData Sentinel:  {nodata}")
        print(f"  NoData Ratio:     {nodata_pct:.3f}%")

        # Scientific assertions
        assert crs == "EPSG:4326", f"Expected EPSG:4326, got {crs}"
        assert abs(bounds.left - 87.70) < 0.01, f"Left bound mismatch: {bounds.left}"
        assert abs(bounds.right - 89.10) < 0.01, f"Right bound mismatch: {bounds.right}"
        assert abs(bounds.bottom - 26.10) < 0.01, f"Bottom bound mismatch: {bounds.bottom}"
        assert abs(bounds.top - 28.10) < 0.01, f"Top bound mismatch: {bounds.top}"
        assert min_elev < 100.0, f"Plains elevation should be < 100m, got {min_elev}"
        assert max_elev > 7000.0, f"Himalayan peak elevation should be > 7000m, got {max_elev}"

        print("  [STATUS] ALL VERIFICATION CHECKS PASSED.")
        print("-" * 80)

        return {
            "path": str(dem_path),
            "width": width,
            "height": height,
            "crs": crs,
            "bounds": (bounds.left, bounds.bottom, bounds.right, bounds.top),
            "resolution": (res_x, res_y),
            "min_elevation": min_elev,
            "max_elevation": max_elev,
            "mean_elevation": mean_elev,
            "nodata_pct": nodata_pct,
        }


if __name__ == "__main__":
    build_teesta_dem()
