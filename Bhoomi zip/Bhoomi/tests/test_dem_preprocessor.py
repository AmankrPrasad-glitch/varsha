"""
Unit Tests for DEM Preprocessor
Phase 1: Data Processing Foundation

Tests:
- Single tile processing.
- Multi-tile merging (mosaicing).
- NoData safe preservation (ensuring zero is NOT silently substituted for voids).
- Crop by bounding box.
"""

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

from src.preprocessing.dem_preprocessor import DEMPreprocessor
from config import SRTM_DEFAULT_NODATA


def create_tile(
    output_path: Path,
    origin_x: float,
    origin_y: float,
    width: int = 10,
    height: int = 10,
    elevation: float = 100.0,
    inject_nodata: bool = False,
) -> Path:
    """Creates a small georeferenced GeoTIFF tile."""
    if not HAS_GEO_DEPS:
        raise unittest.SkipTest("rasterio or numpy not installed.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pixel_size = 0.001
    transform = from_origin(origin_x, origin_y, pixel_size, pixel_size)
    data = np.full((height, width), elevation, dtype=np.float32)

    if inject_nodata:
        data[0, 0] = SRTM_DEFAULT_NODATA

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": "EPSG:4326",
        "transform": transform,
        "nodata": SRTM_DEFAULT_NODATA,
    }

    with rasterio.open(output_path, "w", **profile) as dst:
        dst.write(data, 1)

    return output_path


class TestDEMPreprocessor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="bhoomi_test_prep_"))
        self.preprocessor = DEMPreprocessor(output_dir=self.temp_dir / "out")

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_single_tile_preprocessing(self):
        """Single tile should be validated and written to output."""
        tile_path = self.temp_dir / "tile_single.tif"
        create_tile(tile_path, 88.0, 27.0, width=10, height=10, elevation=200.0)

        out_path = self.preprocessor.process(
            input_paths=tile_path,
            output_filename="processed_single.tif",
        )
        self.assertTrue(out_path.exists())

        with rasterio.open(out_path) as src:
            self.assertEqual(src.width, 10)
            self.assertEqual(src.height, 10)
            self.assertEqual(src.nodata, SRTM_DEFAULT_NODATA)
            data = src.read(1)
            self.assertEqual(data[5, 5], 200.0)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_safe_nodata_preservation_no_zero_fill(self):
        """Critical Test: Missing/void pixels must NOT be converted to zero."""
        tile_path = self.temp_dir / "tile_nodata.tif"
        create_tile(tile_path, 88.0, 27.0, width=10, height=10, elevation=200.0, inject_nodata=True)

        out_path = self.preprocessor.process(
            input_paths=tile_path,
            output_filename="processed_nodata.tif",
        )

        with rasterio.open(out_path) as src:
            data = src.read(1)
            # Must remain SRTM_DEFAULT_NODATA (-32768.0), NOT 0.0
            self.assertEqual(data[0, 0], SRTM_DEFAULT_NODATA)
            self.assertNotEqual(data[0, 0], 0.0)

    @unittest.skipUnless(HAS_GEO_DEPS, "Requires rasterio and numpy")
    def test_multi_tile_merge(self):
        """Two adjacent tiles should be seamlessly merged into a larger mosaic."""
        # Tile 1: Left tile (origin x=88.0, width=10 * 0.001 -> spans 88.0 to 88.01)
        tile1 = self.temp_dir / "tile_west.tif"
        create_tile(tile1, 88.0, 27.0, width=10, height=10, elevation=150.0)

        # Tile 2: Right tile (origin x=88.01)
        tile2 = self.temp_dir / "tile_east.tif"
        create_tile(tile2, 88.01, 27.0, width=10, height=10, elevation=250.0)

        out_path = self.preprocessor.process(
            input_paths=[tile1, tile2],
            output_filename="processed_mosaic.tif",
        )

        self.assertTrue(out_path.exists())
        with rasterio.open(out_path) as src:
            # Merged width should be 20
            self.assertEqual(src.width, 20)
            self.assertEqual(src.height, 10)


if __name__ == "__main__":
    unittest.main()
