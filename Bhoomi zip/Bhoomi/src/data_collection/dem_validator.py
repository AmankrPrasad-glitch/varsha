"""
BHOOMI DEM Validation Module
Phase 1: Data Processing Foundation

Provides comprehensive integrity and spatial validation for SRTM GeoTIFF DEM files:
- Detects GeoTIFF files in directories.
- Reads metadata (driver, CRS, bounds, dimensions, resolution, nodata).
- Validates CRS consistency.
- Inspects NoData values and void percentages.
- Validates physical elevation ranges (filtering void/NoData pixels).
- Identifies corrupt, invalid, or missing input rasters.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
import logging
import sys

# Add project root to sys.path if running as standalone
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    import numpy as np
except ImportError:
    np = None

try:
    import rasterio
    from rasterio.crs import CRS
    from rasterio.errors import RasterioIOError
except ImportError:
    rasterio = None
    CRS = None
    RasterioIOError = Exception

from config import (
    DEFAULT_CRS,
    SRTM_DEFAULT_NODATA,
    VALID_ELEVATION_MIN_METERS,
    VALID_ELEVATION_MAX_METERS,
    MAX_NODATA_WARNING_PERCENT,
    configure_logging,
)

logger = configure_logging()

# Supported GeoTIFF extensions
GEOTIFF_EXTENSIONS = {".tif", ".tiff", ".geotiff", ".gtiff"}


@dataclass
class DEMValidationResult:
    """Structured report returned for each validated DEM file."""
    file_path: str
    is_valid: bool = False
    exists: bool = False
    is_geotiff: bool = False
    crs: Optional[str] = None
    crs_valid: bool = False
    width: int = 0
    height: int = 0
    bands: int = 0
    resolution: Tuple[float, float] = (0.0, 0.0)
    bounds: Optional[Tuple[float, float, float, float]] = None
    nodata_value: Optional[float] = None
    nodata_count: int = 0
    nodata_percent: float = 0.0
    valid_pixel_count: int = 0
    min_elevation: Optional[float] = None
    max_elevation: Optional[float] = None
    mean_elevation: Optional[float] = None
    elevation_in_bounds: bool = False
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to serializable dictionary."""
        return asdict(self)


def detect_dem_files(directory: Path) -> List[Path]:
    """
    Scans a directory recursively to detect GeoTIFF DEM files.

    Args:
        directory: Directory path to scan.

    Returns:
        List of Path objects for detected GeoTIFF files, sorted alphabetically.
    """
    if not directory.exists() or not directory.is_dir():
        logger.warning(f"Target directory does not exist or is not a directory: {directory}")
        return []

    detected: List[Path] = []
    for file_path in directory.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in GEOTIFF_EXTENSIONS:
            detected.append(file_path)

    detected.sort()
    logger.info(f"Detected {len(detected)} GeoTIFF file(s) in {directory}")
    return detected


def validate_dem_file(
    file_path: Path,
    expected_crs: Optional[str] = DEFAULT_CRS,
    allow_missing: bool = False,
) -> DEMValidationResult:
    """
    Performs comprehensive validation of a single DEM GeoTIFF file.

    Args:
        file_path: Path to the DEM raster file.
        expected_crs: Optional expected CRS string (e.g., 'EPSG:4326').
        allow_missing: If True, missing file does not raise an exception, records error in result.

    Returns:
        DEMValidationResult containing full inspection details and pass/fail status.
    """
    file_path = Path(file_path)
    result = DEMValidationResult(file_path=str(file_path))

    # 1. Check file existence
    if not file_path.exists():
        msg = f"DEM file does not exist: {file_path}"
        result.errors.append(msg)
        logger.error(msg)
        return result

    result.exists = True

    # 2. Check extension
    if file_path.suffix.lower() not in GEOTIFF_EXTENSIONS:
        msg = f"File is not a GeoTIFF: expected extension {GEOTIFF_EXTENSIONS}, got {file_path.suffix}"
        result.errors.append(msg)
        logger.warning(msg)
        return result

    result.is_geotiff = True

    # 3. Check dependencies
    if rasterio is None or np is None:
        msg = "Missing required libraries: rasterio and numpy are required for DEM validation."
        result.errors.append(msg)
        logger.error(msg)
        return result

    # 4. Open raster and inspect metadata
    try:
        with rasterio.open(file_path) as src:
            result.width = src.width
            result.height = src.height
            result.bands = src.count

            # Resolution from affine transform (pixel width, pixel height absolute)
            res_x = abs(src.transform.a)
            res_y = abs(src.transform.e)
            result.resolution = (res_x, res_y)

            # Spatial bounds: (left, bottom, right, top)
            result.bounds = (src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top)

            # Check dimensions
            if src.width <= 0 or src.height <= 0:
                result.errors.append(f"Invalid raster dimensions: {src.width}x{src.height}")

            if src.count != 1:
                result.warnings.append(
                    f"Unexpected band count: DEMs are expected to have 1 band, found {src.count}"
                )

            # 5. Check CRS
            if src.crs is None:
                result.errors.append("Raster does not define a Coordinate Reference System (CRS is None).")
            else:
                crs_str = src.crs.to_string()
                result.crs = crs_str

                if expected_crs:
                    try:
                        expected_parsed = CRS.from_user_input(expected_crs)
                        if src.crs == expected_parsed:
                            result.crs_valid = True
                        else:
                            result.warnings.append(
                                f"CRS mismatch: file CRS is {crs_str}, expected {expected_crs}"
                            )
                    except Exception as crs_err:
                        result.warnings.append(f"Could not parse expected CRS '{expected_crs}': {crs_err}")
                else:
                    result.crs_valid = True

            # 6. Check NoData value
            nodata_val = src.nodata
            if nodata_val is None:
                result.warnings.append(
                    f"NoData value not explicitly defined in raster header. Defaulting to {SRTM_DEFAULT_NODATA}"
                )
                nodata_val = SRTM_DEFAULT_NODATA

            result.nodata_value = float(nodata_val)

            # 7. Read band data & evaluate pixel values
            # Read first band
            data = src.read(1)
            total_pixels = data.size

            # Identify NoData / void pixels
            # Handles floating point and integer sentinel equality, plus NaN/Inf
            is_nodata = (data == nodata_val) | np.isnan(data) | np.isinf(data)
            nodata_count = int(np.sum(is_nodata))
            valid_pixels = total_pixels - nodata_count

            result.nodata_count = nodata_count
            result.valid_pixel_count = valid_pixels
            result.nodata_percent = round((nodata_count / total_pixels) * 100.0, 2) if total_pixels > 0 else 0.0

            if result.nodata_percent > MAX_NODATA_WARNING_PERCENT:
                result.warnings.append(
                    f"High NoData percentage: {result.nodata_percent}% void pixels "
                    f"(threshold: {MAX_NODATA_WARNING_PERCENT}%)"
                )

            # 8. Check physical elevation values among valid pixels
            if valid_pixels > 0:
                valid_data = data[~is_nodata]
                min_elev = float(np.min(valid_data))
                max_elev = float(np.max(valid_data))
                mean_elev = float(np.mean(valid_data))

                result.min_elevation = round(min_elev, 2)
                result.max_elevation = round(max_elev, 2)
                result.mean_elevation = round(mean_elev, 2)

                # Physical terrestrial elevation bounds check
                elev_valid = True
                if min_elev < VALID_ELEVATION_MIN_METERS:
                    result.errors.append(
                        f"Elevation min ({min_elev}m) is below terrestrial limit ({VALID_ELEVATION_MIN_METERS}m)."
                    )
                    elev_valid = False

                if max_elev > VALID_ELEVATION_MAX_METERS:
                    result.errors.append(
                        f"Elevation max ({max_elev}m) exceeds terrestrial limit ({VALID_ELEVATION_MAX_METERS}m)."
                    )
                    elev_valid = False

                result.elevation_in_bounds = elev_valid
            else:
                result.errors.append("Raster contains zero valid elevation pixels (all pixels are NoData).")
                result.elevation_in_bounds = False

    except RasterioIOError as err:
        msg = f"Failed to open or decode raster {file_path}: {err}"
        result.errors.append(msg)
        logger.error(msg)
    except Exception as err:
        msg = f"Unexpected error while validating {file_path}: {err}"
        result.errors.append(msg)
        logger.exception(msg)

    # 9. Overall validity decision
    result.is_valid = (len(result.errors) == 0 and result.exists and result.is_geotiff and result.elevation_in_bounds)

    if result.is_valid:
        logger.info(
            f"Validation PASSED: {file_path.name} | Dimensions: {result.width}x{result.height} | "
            f"CRS: {result.crs} | Elevations: [{result.min_elevation}m, {result.max_elevation}m]"
        )
    else:
        logger.warning(
            f"Validation FAILED: {file_path.name} | Errors: {result.errors} | Warnings: {result.warnings}"
        )

    return result


def validate_directory(
    directory: Path,
    expected_crs: Optional[str] = DEFAULT_CRS,
) -> List[DEMValidationResult]:
    """
    Validates all detected GeoTIFF DEM files in a directory.

    Args:
        directory: Directory to search and validate.
        expected_crs: Optional expected CRS string.

    Returns:
        List of DEMValidationResult objects.
    """
    files = detect_dem_files(directory)
    if not files:
        logger.warning(f"No GeoTIFF files found to validate in {directory}")
        return []

    return [validate_dem_file(f, expected_crs=expected_crs) for f in files]


if __name__ == "__main__":
    from config import RAW_SRTM_DIR

    logger.info("Running standalone DEM Validator...")
    results = validate_directory(RAW_SRTM_DIR)
    if not results:
        print(f"\n[DEM Validator] No GeoTIFF files found in {RAW_SRTM_DIR}.")
        print("Please place raw SRTM GeoTIFF tiles in the data/raw/srtm/ directory.\n")
    else:
        print(f"\nValidated {len(results)} file(s):")
        for res in results:
            status = "VALID" if res.is_valid else "INVALID"
            print(f" - [{status}] {res.file_path}: {len(res.errors)} errors, {len(res.warnings)} warnings")
