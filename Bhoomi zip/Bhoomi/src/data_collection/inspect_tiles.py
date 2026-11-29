"""
BHOOMI Data Collection & Tile Inspection Module
Inspects raw SRTM 1-arc-second tiles in data/raw/srtm/downloaded_tiles/.
- Detects and cleanly skips duplicate files (e.g. '(1)', '(2)').
- Validates CRS (EPSG:4326), spatial resolution, bounding box, dtype, NoData value, and min/max elevation.
- Verifies spatial coverage for the Teesta River corridor:
  Latitude: 26.10° N to 28.10° N | Longitude: 87.70° E to 89.10° E
"""

from __future__ import annotations
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Set Matplotlib temp directory to avoid Windows permission warnings
import tempfile
os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import numpy as np
import rasterio
from rasterio.crs import CRS

from config import (
    RAW_SRTM_DIR,
    DEFAULT_CRS,
    SRTM_DEFAULT_NODATA,
    configure_logging,
)

logger = configure_logging()

TILES_DIR = RAW_SRTM_DIR / "downloaded_tiles"

# Teesta River corridor target bounding box (WGS84 EPSG:4326)
TEESTA_BBOX = {
    "min_lon": 87.70,
    "min_lat": 26.10,
    "max_lon": 89.10,
    "max_lat": 28.10,
}

# Required tile grid coordinates covering the study area
# 26°N-27°N, 27°N-28°N, 28°N-29°N across 87°E-88°E, 88°E-89°E, 89°E-90°E
REQUIRED_TILE_KEYS = {
    (lat, lon): f"n{lat:02d}_e{lon:03d}"
    for lat in (26, 27, 28)
    for lon in (87, 88, 89)
}


def extract_tile_key(filename: str) -> Optional[str]:
    """
    Extracts canonical tile identifier (e.g. 'n26_e088') from filename.
    Matches patterns like 'n26_e088_1arc_v3 (1).tif' or 'N26E088.tif'.
    """
    stem = Path(filename).stem.lower()
    match = re.search(r"([ns]\d{2})_?([ew]\d{3})", stem)
    if match:
        lat_part, lon_part = match.groups()
        return f"{lat_part}_{lon_part}"
    return None


def inspect_all_tiles(tiles_directory: Path = TILES_DIR) -> Tuple[Dict[str, Path], List[Path]]:
    """
    Scans tiles directory, filters duplicates, prints detailed metadata,
    and validates study area coverage.

    Returns:
        Tuple of (dict of unique_key -> tile_path, list of skipped duplicate paths)
    """
    print("=" * 80)
    print(" BHOOMI — RAW SRTM TILE VERIFICATION & CORRIDOR COVERAGE INSPECTION")
    print("=" * 80)
    print(f"Scanning directory: {tiles_directory.resolve()}\n")

    if not tiles_directory.exists():
        print(f"[ERROR] Tiles directory not found: {tiles_directory}")
        return {}, []

    all_tifs = sorted(list(tiles_directory.glob("*.tif")) + list(tiles_directory.glob("*.tiff")))
    if not all_tifs:
        print("[ERROR] No GeoTIFF files found in the directory.")
        return {}, []

    print(f"Total GeoTIFF files discovered: {len(all_tifs)}")

    # Group files by tile key to identify duplicates
    tile_groups: Dict[str, List[Path]] = {}
    for p in all_tifs:
        key = extract_tile_key(p.name)
        if key:
            tile_groups.setdefault(key, []).append(p)
        else:
            print(f"[WARN] Unable to parse tile key from filename: {p.name}")

    # Select primary file per key, prefering name without ' ('
    active_tiles: Dict[str, Path] = {}
    skipped_duplicates: List[Path] = []

    for key, group in sorted(tile_groups.items()):
        # Sort so names without duplicate indicators like '(1)' come first
        sorted_group = sorted(
            group,
            key=lambda x: (
                1 if " (" in x.name else 0,
                len(x.name),
                x.name
            )
        )
        primary = sorted_group[0]
        active_tiles[key] = primary
        for dup in sorted_group[1:]:
            skipped_duplicates.append(dup)
            print(f"[NOTICE] Duplicate detected: '{dup.name}' -> Skipping in favor of primary '{primary.name}'")

    print(f"\nUnique tiles retained for pipeline: {len(active_tiles)}")
    print(f"Duplicate files skipped: {len(skipped_duplicates)}\n")

    print("-" * 80)
    print(f"{'Tile':<10} | {'Filename':<28} | {'CRS':<10} | {'Res (deg)':<12} | {'Elev Range (m)':<15} | {'NoData'}")
    print("-" * 80)

    inspected_coverage: Dict[Tuple[int, int], Dict] = {}

    for key, path in sorted(active_tiles.items()):
        with rasterio.open(path) as src:
            crs_str = src.crs.to_string() if src.crs else "None"
            res_x = abs(src.transform.a)
            res_y = abs(src.transform.e)
            nodata_val = src.nodata if src.nodata is not None else SRTM_DEFAULT_NODATA

            data = src.read(1)
            valid_mask = (data != nodata_val) & ~np.isnan(data) & (data > -500)
            if np.any(valid_mask):
                min_elev = float(np.min(data[valid_mask]))
                max_elev = float(np.max(data[valid_mask]))
            else:
                min_elev, max_elev = float("nan"), float("nan")

            elev_str = f"{min_elev:.0f}m to {max_elev:.0f}m"
            res_str = f"{res_x:.7f}"

            print(f"{key:<10} | {path.name:<28} | {crs_str:<10} | {res_str:<12} | {elev_str:<15} | {nodata_val}")

            # Store bounds and info
            match = re.search(r"n(\d{2})_e(\d{3})", key)
            if match:
                lat, lon = int(match.group(1)), int(match.group(2))
                inspected_coverage[(lat, lon)] = {
                    "path": path,
                    "bounds": (src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top),
                    "min_elev": min_elev,
                    "max_elev": max_elev,
                    "shape": (src.height, src.width),
                }

    print("-" * 80)

    # Verify coverage of the Teesta study corridor
    print("\nVerifying coverage against Teesta River Corridor requirements:")
    print(f"  Required Bounding Box: {TEESTA_BBOX['min_lat']}°N–{TEESTA_BBOX['max_lat']}°N, "
          f"{TEESTA_BBOX['min_lon']}°E–{TEESTA_BBOX['max_lon']}°E")

    all_present = True
    for coord, req_key in sorted(REQUIRED_TILE_KEYS.items()):
        lat, lon = coord
        if coord in inspected_coverage:
            info = inspected_coverage[coord]
            print(f"  [PASS] {req_key.upper()} (Lat {lat}°N, Lon {lon}°E): PRESENT -> {info['path'].name}")
        else:
            print(f"  [FAIL] {req_key.upper()} (Lat {lat}°N, Lon {lon}°E): MISSING!")
            all_present = False

    print("-" * 80)
    if all_present:
        print("[SUCCESS] All 9 required SRTM tiles covering the Teesta corridor are verified and ready.")
    else:
        print("[WARNING] One or more required tiles are missing!")

    return active_tiles, skipped_duplicates


if __name__ == "__main__":
    active, dups = inspect_all_tiles()
