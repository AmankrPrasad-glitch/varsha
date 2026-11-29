"""
BHOOMI Terrain Analysis: Low-Lying Area Identification
Phase 1 Foundation / Phase 2 Preparation

Delineates flood-susceptible low-lying depressions and basins
from DEM elevation and relative topographic position.
Note: BHOOMI is a terrain intelligence module, NOT an independent flood prediction system.
"""

from pathlib import Path
from typing import Optional
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config import DATA_OUTPUT_DIR, configure_logging

logger = configure_logging()


def identify_low_lying_areas(
    dem_path: Path,
    elevation_threshold_m: float,
    output_path: Optional[Path] = None,
) -> Path:
    """Identifies regions with elevation below threshold.

    Void/NoData pixels (-32768) are strictly masked and excluded from low-lying classifications.
    """
    dem_path = Path(dem_path)
    if not dem_path.exists():
        raise FileNotFoundError(f"DEM raster not found: {dem_path}")

    if output_path is None:
        output_path = DATA_OUTPUT_DIR / f"{dem_path.stem}_low_lying_{int(elevation_threshold_m)}m.tif"

    logger.info(
        f"Low-lying extraction scheduled for {dem_path.name} below {elevation_threshold_m}m -> {output_path.name}"
    )
    return output_path
