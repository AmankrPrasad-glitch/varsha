"""
Unit Tests for Metadata Generator
Phase 1: Data Processing Foundation

Tests:
- Generation of standardized JSON metadata for DEM rasters.
- Schema completeness (input filenames, source, CRS, resolution, dimensions, units, nodata, date).
- Error handling on missing files.
- Accuracy of extracted terrain statistics.
"""

import json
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

from src.preprocessing.metadata_generator import MetadataGenerator, DEMMetadata
from config import SRTM_DEFAULT_NODATA, ELEVATION_UNITS


def create_synthetic_raster(
    output_path: Path,
    width: int = 10,
    height: int = 10,
    elevation: float = 350.0,
    crs: str = "EPSG:4326",
) -> Path:
    """Helper to generate a synthetic GeoTIFF for metadata testing."""
    if not HAS_GEO_DEPS:
        raise unittest.SkipTest("rasterio or numpy not installed.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    transform = from_origin(88.5, 27.2, 0.000833, 0.000833)
    data = np.full((height, width), elevation, dtype=np.float32)

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": crs,
        "transform": transform,
        "nodata": SRTM_DEFAULT_NODATA,
    }

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(data, 1)

    return output_path


class TestMetadataGenerator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="bhoomi_test_meta_"))
        self.generator = MetadataGenerator(output_dir=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_missing_raster_raises_file_not_found(self):
        """Passing a non-existent raster must raise FileNotFoundError."""
        non_existent = self.temp_dir / "does_not_exist.tif"
        with self.assertRaises(FileNotFoundError):
            self.generator.generate(non_existent)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_metadata_generation_and_fields(self):
        """Generated metadata JSON must be valid and contain all mandatory fields."""
        raster_path = self.temp_dir / "sample_processed.tif"
        create_synthetic_raster(raster_path, width=12, height=14, elevation=420.0)

        input_files = ["N27E088.tif", "N27E089.tif"]
        json_path = self.generator.generate(
            processed_raster_path=raster_path,
            input_filenames=input_files,
            source_dataset="NASA SRTM GL1",
        )

        self.assertTrue(json_path.exists())

        # Load and verify JSON contents
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Mandatory fields checks
        self.assertEqual(data["input_filenames"], input_files)
        self.assertEqual(data["source_dataset"], "NASA SRTM GL1")
        self.assertEqual(data["crs"], "EPSG:4326")
        self.assertEqual(data["elevation_units"], ELEVATION_UNITS)
        self.assertEqual(data["nodata_value"], SRTM_DEFAULT_NODATA)
        self.assertEqual(data["output_filename"], "sample_processed.tif")

        # Dimensions & resolution
        self.assertEqual(data["raster_dimensions"]["width"], 12)
        self.assertEqual(data["raster_dimensions"]["height"], 14)
        self.assertIn("x_resolution", data["resolution"])
        self.assertIn("y_resolution", data["resolution"])

        # Timestamp format check
        self.assertIn("processing_date", data)
        self.assertTrue(len(data["processing_date"]) > 10)

        # Terrain statistics check
        stats = data["elevation_stats"]
        self.assertEqual(stats["min_elevation_m"], 420.0)
        self.assertEqual(stats["max_elevation_m"], 420.0)
        self.assertEqual(stats["mean_elevation_m"], 420.0)
        self.assertEqual(stats["valid_pixels"], 12 * 14)
        self.assertEqual(stats["nodata_pixels"], 0)


if __name__ == "__main__":
    unittest.main()
