"""
BHOOMI Data Collection Module
Phase 1: Data Processing Foundation

Module for downloading and organizing SRTM Digital Elevation Model (DEM) tiles.
Note: Raw downloaded SRTM files must remain unchanged in data/raw/srtm/.
"""

from pathlib import Path
from typing import Optional
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config import RAW_SRTM_DIR, configure_logging

logger = configure_logging()


def format_srtm_tile_name(lat: float, lon: float) -> str:
    """Formats standard SRTM 1-arc-second tile name (e.g. 'N26E088')."""
    lat_prefix = "N" if lat >= 0 else "S"
    lon_prefix = "E" if lon >= 0 else "W"
    return f"{lat_prefix}{abs(int(lat)):02d}{lon_prefix}{abs(int(lon)):03d}"


def get_raw_srtm_tile_path(lat: float, lon: float, extension: str = ".tif") -> Path:
    """Returns expected file path for a given SRTM tile in data/raw/srtm/."""
    tile_name = format_srtm_tile_name(lat, lon)
    return RAW_SRTM_DIR / f"{tile_name}{extension}"


if __name__ == "__main__":
    print(f"BHOOMI Raw SRTM Tile Directory: {RAW_SRTM_DIR}")
    print(f"Example Teesta Basin Tile Path: {get_raw_srtm_tile_path(26.5, 88.5)}")
