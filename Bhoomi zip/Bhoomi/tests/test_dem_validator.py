"""
Unit Tests for DEM Validator
Phase 1: Data Processing Foundation

Tests:
- DEM file detection.
- Missing file reporting.
- Metadata and CRS verification.
- NoData pixel detection.
- Physical elevation bounds checking.
Uses synthetic GeoTIFF rasters in a temporary directory.
"""

import os
import shutil
import tempfile
import unittest
from pathlib import Path

# Add project root to path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    HAS_GEO_DEPS = True
except ImportError:
    HAS_GEO_DEPS = False

from src.data_collection.dem_validator import (
    detect_dem_files,
    validate_dem_file,
    DEMValidationResult,
)
from config import SRTM_DEFAULT_NODATA


def create_synthetic_dem(
    output_path: Path,
    width: int = 20,
    height: int = 20,
    crs: str = "EPSG:4326",
    nodata: float = SRTM_DEFAULT_NODATA,
    elevation_fill: float = 150.0,
    inject_nodata_count: int = 0,
    inject_extreme_elevation: float = None,
) -> Path:
    """Helper to write a temporary synthetic GeoTIFF raster."""
    if not HAS_GEO_DEPS:
        raise unittest.SkipTest("rasterio or numpy not installed.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    transform = from_origin(88.0, 27.0, 0.000833333333333, 0.000833333333333)

    data = np.full((height, width), elevation_fill, dtype=np.float32)

    if inject_nodata_count > 0:
        flat = data.ravel()
        flat[:inject_nodata_count] = nodata

    if inject_extreme_elevation is not None:
        data[0, 0] = inject_extreme_elevation

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": crs,
        "transform": transform,
        "nodata": nodata,
    }

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(data, 1)

    return output_path


class TestDEMValidator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="bhoomi_test_val_"))

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_missing_file_validation(self):
        """Validating a non-existent file should report exists=False and an error."""
        non_existent = self.temp_dir / "non_existent.tif"
        result = validate_dem_file(non_existent)
        self.assertFalse(result.exists)
        self.assertFalse(result.is_valid)
        self.assertTrue(any("does not exist" in err for err in result.errors))

    def test_non_geotiff_extension_rejection(self):
        """Files without GeoTIFF extension should be flagged as non-geotiff."""
        txt_file = self.temp_dir / "notes.txt"
        txt_file.write_text("not a geotiff")
        result = validate_dem_file(txt_file)
        self.assertTrue(result.exists)
        self.assertFalse(result.is_geotiff)
        self.assertFalse(result.is_valid)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_detect_dem_files(self):
        """Scanner should detect GeoTIFF files and ignore other files."""
        tif1 = self.temp_dir / "tile1.tif"
        tif2 = self.temp_dir / "sub" / "tile2.TIFF"
        txt = self.temp_dir / "tile1.txt"

        create_synthetic_dem(tif1)
        create_synthetic_dem(tif2)
        txt.write_text("random")

        detected = detect_dem_files(self.temp_dir)
        self.assertEqual(len(detected), 2)
        detected_names = [p.name.lower() for p in detected]
        self.assertIn("tile1.tif", detected_names)
        self.assertIn("tile2.tiff", detected_names)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_valid_synthetic_dem(self):
        """A valid DEM raster should pass all validation checks."""
        valid_tif = self.temp_dir / "valid_dem.tif"
        create_synthetic_dem(valid_tif, width=15, height=15, elevation_fill=250.0)

        result = validate_dem_file(valid_tif, expected_crs="EPSG:4326")
        self.assertTrue(result.is_valid)
        self.assertTrue(result.exists)
        self.assertTrue(result.crs_valid)
        self.assertTrue(result.elevation_in_bounds)
        self.assertEqual(result.width, 15)
        self.assertEqual(result.height, 15)
        self.assertEqual(result.min_elevation, 250.0)
        self.assertEqual(result.max_elevation, 250.0)
        self.assertEqual(result.nodata_count, 0)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_nodata_detection(self):
        """Validator must accurately count NoData pixels and compute percentage."""
        nodata_tif = self.temp_dir / "nodata_dem.tif"
        total_pixels = 20 * 20
        injected_nodata = 40  # 10%
        create_synthetic_dem(
            nodata_tif, width=20, height=20, elevation_fill=300.0, inject_nodata_count=injected_nodata
        )

        result = validate_dem_file(nodata_tif)
        self.assertTrue(result.is_valid)
        self.assertEqual(result.nodata_count, injected_nodata)
        self.assertEqual(result.valid_pixel_count, total_pixels - injected_nodata)
        self.assertAlmostEqual(result.nodata_percent, 10.0, places=1)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_crs_mismatch_warning(self):
        """CRS differing from expected should log a warning."""
        utm_tif = self.temp_dir / "utm_dem.tif"
        create_synthetic_dem(utm_tif, crs="EPSG:3857")

        result = validate_dem_file(utm_tif, expected_crs="EPSG:4326")
        self.assertFalse(result.crs_valid)
        self.assertTrue(any("CRS mismatch" in w for w in result.warnings))

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_physical_elevation_bounds_failure(self):
        """Elevation values outside terrestrial physics must fail validation."""
        extreme_tif = self.temp_dir / "extreme_dem.tif"
        create_synthetic_dem(extreme_tif, elevation_fill=200.0, inject_extreme_elevation=15000.0)

        result = validate_dem_file(extreme_tif)
        self.assertFalse(result.is_valid)
        self.assertFalse(result.elevation_in_bounds)
        self.assertTrue(any("exceeds terrestrial limit" in err for err in result.errors))


if __name__ == "__main__":
    unittest.main()
