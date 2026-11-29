"""
BHOOMI Central Configuration Module
Phase 1: Data Processing Foundation

Defines filesystem paths, coordinate systems, NoData parameters,
and processing thresholds. Windows-compatible via pathlib.Path.
"""

from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import logging
import sys

# -----------------------------------------------------------------------------
# Base Directory
# -----------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent

# -----------------------------------------------------------------------------
# Data & Output Directories
# -----------------------------------------------------------------------------
DATA_DIR: Path = BASE_DIR / "data"
RAW_SRTM_DIR: Path = DATA_DIR / "raw" / "srtm"
PROCESSED_DEM_DIR: Path = DATA_DIR / "processed"
DATA_OUTPUT_DIR: Path = DATA_DIR / "output"

OUTPUTS_DIR: Path = BASE_DIR / "outputs"
MAP_OUTPUT_DIR: Path = OUTPUTS_DIR / "maps"
REPORT_OUTPUT_DIR: Path = OUTPUTS_DIR / "reports"
METADATA_OUTPUT_DIR: Path = OUTPUTS_DIR / "metadata"

TESTS_DIR: Path = BASE_DIR / "tests"

# Ensure all primary runtime directories exist
ALL_DIRS = [
    RAW_SRTM_DIR,
    PROCESSED_DEM_DIR,
    DATA_OUTPUT_DIR,
    MAP_OUTPUT_DIR,
    REPORT_OUTPUT_DIR,
    METADATA_OUTPUT_DIR,
    TESTS_DIR,
]

for directory in ALL_DIRS:
    directory.mkdir(parents=True, exist_ok=True)

# -----------------------------------------------------------------------------
# Coordinate Reference System (CRS) Settings
# -----------------------------------------------------------------------------
# SRTM tiles are natively distributed in WGS 84 geographic coordinates (EPSG:4326)
DEFAULT_CRS: str = "EPSG:4326"

# Supported target CRS options for projection (e.g. UTM Zone 45N for Eastern Himalayas/Teesta basin)
SUPPORTED_CRS: list[str] = [
    "EPSG:4326",   # WGS 84 Geographic
    "EPSG:32645",  # WGS 84 / UTM Zone 45N (Northern Bengal, Sikkim, Teesta basin)
    "EPSG:3857",   # Web Mercator
]

# -----------------------------------------------------------------------------
# Elevation & NoData Validation Thresholds
# -----------------------------------------------------------------------------
# Standard SRTM NoData sentinel value for 16-bit signed integer rasters
SRTM_DEFAULT_NODATA: float = -32768.0

# Terrestrial physical elevation boundaries in meters
# Dead Sea is ~ -430m; Mount Everest is ~ 8848.86m
VALID_ELEVATION_MIN_METERS: float = -500.0
VALID_ELEVATION_MAX_METERS: float = 8849.0

# Elevation units contract (SRTM elevations are strictly in meters)
ELEVATION_UNITS: str = "meters"

# Maximum acceptable void/NoData percentage before triggering a data warning
MAX_NODATA_WARNING_PERCENT: float = 20.0

# -----------------------------------------------------------------------------
# Study Area Configuration (Pending Teesta Study Region Finalization)
# -----------------------------------------------------------------------------
# Do not hardcode a bounding box yet. Set to None until the Teesta boundary is finalized.
# Expected format when set: (min_lon, min_lat, max_lon, max_lat) in WGS 84
STUDY_AREA_BBOX: Optional[Tuple[float, float, float, float]] = None

# Optional path to a GeoJSON / Shapefile vector boundary for clipping
STUDY_AREA_VECTOR_PATH: Optional[Path] = None

# -----------------------------------------------------------------------------
# GeoTIFF Output Creation Options
# -----------------------------------------------------------------------------
# LZW lossless compression, tiled storage for optimized windowed reading
GEOTIFF_DEFAULT_PROFILE: Dict[str, Any] = {
    "driver": "GTiff",
    "compress": "lzw",
    "tiled": True,
    "blockxsize": 256,
    "blockysize": 256,
    "nodata": SRTM_DEFAULT_NODATA,
}

# -----------------------------------------------------------------------------
# Central Logging Setup
# -----------------------------------------------------------------------------
LOG_LEVEL: int = logging.INFO
LOG_FORMAT: str = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"


def configure_logging(level: int = LOG_LEVEL) -> logging.Logger:
    """Configures and returns the root BHOOMI logger."""
    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )
    return logging.getLogger("bhoomi")
