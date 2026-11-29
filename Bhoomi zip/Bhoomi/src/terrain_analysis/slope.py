"""
BHOOMI Terrain Analysis: Slope & Aspect
Phase 1 Foundation / Phase 2 Preparation

Computes terrain slope gradient (degrees and percentage) and aspect vectors.
"""

from pathlib import Path
from typing import Optional
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from config import DATA_OUTPUT_DIR, configure_logging

logger = configure_logging()


def calculate_slope(dem_path: Path, output_path: Optional[Path] = None) -> Path:
    """Computes slope raster in degrees from input DEM.

    Phase 2 core analytical component.
    """
    dem_path = Path(dem_path)
    if not dem_path.exists():
        raise FileNotFoundError(f"DEM raster not found: {dem_path}")

    if output_path is None:
        output_path = DATA_OUTPUT_DIR / f"{dem_path.stem}_slope.tif"

    logger.info(f"Slope calculation scheduled for {dem_path.name} -> {output_path.name}")
    # Implementation will utilize numpy gradient / Horn's algorithm in Phase 2
    return output_path
