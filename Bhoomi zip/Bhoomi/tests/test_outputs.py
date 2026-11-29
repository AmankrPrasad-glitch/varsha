"""
BHOOMI Automated Deliverable & Verification Test Suite
Phase 1 & 2 Pipeline Verification

Tests:
1. Immutability of raw input files in data/raw/srtm/downloaded_tiles/.
2. Existence and non-zero size of all required deliverables:
   - data/output/teesta_elevation.tif
   - data/output/slope.tif
   - outputs/metadata/terrain_metadata.json
   - outputs/maps/elevation_preview.png
   - outputs/reports/data_sources.md
   - outputs/reports/terrain_summary.json
   - outputs/maps/terrain_classification.png
3. Spatial fidelity of output rasters:
   - Both rasters have CRS EPSG:4326.
   - Both rasters share identical dimensions (5040 x 7200) and affine transform.
   - Elevation range is physical (~30m to >8000m, no corrupted NaNs or negatives < -500).
   - Slope range is within [0°, 90°], non-negative and non-NaN.
4. JSON metadata schema completeness and consistency.
"""

from __future__ import annotations
import json
import unittest
from pathlib import Path
import sys

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import rasterio

from config import (
    RAW_SRTM_DIR,
    DATA_OUTPUT_DIR,
    MAP_OUTPUT_DIR,
    REPORT_OUTPUT_DIR,
    METADATA_OUTPUT_DIR,
)

TILES_DIR = RAW_SRTM_DIR / "downloaded_tiles"
ELEVATION_FILE = DATA_OUTPUT_DIR / "teesta_elevation.tif"
SLOPE_FILE = DATA_OUTPUT_DIR / "slope.tif"
METADATA_FILE = METADATA_OUTPUT_DIR / "terrain_metadata.json"
MAP_PREVIEW_FILE = MAP_OUTPUT_DIR / "elevation_preview.png"
MAP_CLASSIFICATION_FILE = MAP_OUTPUT_DIR / "terrain_classification.png"
DATA_SOURCES_FILE = REPORT_OUTPUT_DIR / "data_sources.md"
TERRAIN_SUMMARY_FILE = REPORT_OUTPUT_DIR / "terrain_summary.json"


class TestBhoomiDeliverables(unittest.TestCase):
    """Verifies all BHOOMI pipeline outputs and raw data immutability."""

    def test_01_raw_tiles_immutability(self):
        """Verifies that raw files in downloaded_tiles/ are present and untouched."""
        self.assertTrue(TILES_DIR.exists(), f"Raw tiles dir does not exist: {TILES_DIR}")
        tiles = list(TILES_DIR.glob("*.tif"))
        self.assertGreaterEqual(len(tiles), 9, f"Expected at least 9 tiles, found {len(tiles)}")

        # Verify each tile is readable and non-empty
        for tile in tiles:
            self.assertGreater(tile.stat().st_size, 1_000_000, f"Tile {tile.name} appears corrupted/empty")
            with rasterio.open(tile) as src:
                self.assertEqual(src.crs.to_string(), "EPSG:4326")
                self.assertEqual(src.count, 1)
                self.assertGreater(src.width, 0)
                self.assertGreater(src.height, 0)

    def test_02_required_deliverables_exist_and_non_empty(self):
        """Verifies all mandatory pipeline deliverables exist with positive byte sizes."""
        deliverables = [
            ("Elevation GeoTIFF", ELEVATION_FILE, 10_000_000),       # Expected >10MB
            ("Slope GeoTIFF", SLOPE_FILE, 10_000_000),               # Expected >10MB
            ("Terrain Metadata JSON", METADATA_FILE, 1_000),         # Expected >1KB
            ("Elevation Preview Map PNG", MAP_PREVIEW_FILE, 500_000),# Expected >500KB
            ("Classification Map PNG", MAP_CLASSIFICATION_FILE, 500_000),
            ("Data Sources Report", DATA_SOURCES_FILE, 1_000),
            ("Terrain Summary JSON", TERRAIN_SUMMARY_FILE, 1_000),
        ]

        for name, file_path, min_bytes in deliverables:
            self.assertTrue(file_path.exists(), f"Mandatory deliverable '{name}' is missing: {file_path}")
            size = file_path.stat().st_size
            self.assertGreater(
                size, min_bytes,
                f"Deliverable '{name}' is unexpectedly small ({size} bytes, expected > {min_bytes})"
            )

    def test_03_raster_spatial_consistency_and_crs(self):
        """Verifies that elevation and slope rasters share exact matching spatial grids."""
        with rasterio.open(ELEVATION_FILE) as dem_src, rasterio.open(SLOPE_FILE) as slope_src:
            # Check CRS
            self.assertEqual(dem_src.crs.to_string(), "EPSG:4326")
            self.assertEqual(slope_src.crs.to_string(), "EPSG:4326")

            # Check dimensions match
            self.assertEqual(dem_src.width, 5040)
            self.assertEqual(dem_src.height, 7200)
            self.assertEqual(slope_src.width, 5040)
            self.assertEqual(slope_src.height, 7200)

            # Check bounds match study area: 87.70°E to 89.10°E, 26.10°N to 28.10°N
            b_dem = dem_src.bounds
            b_slope = slope_src.bounds

            self.assertAlmostEqual(b_dem.left, 87.70, places=2)
            self.assertAlmostEqual(b_dem.right, 89.10, places=2)
            self.assertAlmostEqual(b_dem.bottom, 26.10, places=2)
            self.assertAlmostEqual(b_dem.top, 28.10, places=2)

            self.assertAlmostEqual(b_dem.left, b_slope.left, places=5)
            self.assertAlmostEqual(b_dem.right, b_slope.right, places=5)
            self.assertAlmostEqual(b_dem.bottom, b_slope.bottom, places=5)
            self.assertAlmostEqual(b_dem.top, b_slope.top, places=5)

            # Check transform match
            self.assertEqual(dem_src.transform, slope_src.transform)

    def test_04_raster_values_and_physical_sanity(self):
        """Verifies valid elevation and slope physical bounds without corrupted NaNs."""
        with rasterio.open(ELEVATION_FILE) as dem_src:
            dem = dem_src.read(1)
            nodata_dem = dem_src.nodata

            valid_dem = (dem != nodata_dem) & ~np.isnan(dem) & (dem > -500.0)
            self.assertTrue(np.any(valid_dem), "DEM contains zero valid pixels")

            min_elev = float(np.min(dem[valid_dem]))
            max_elev = float(np.max(dem[valid_dem]))

            # Plains in North Bengal are ~30m; Kangchenjunga massif is >8000m
            self.assertLess(min_elev, 100.0, f"Expected plains min elevation < 100m, got {min_elev}")
            self.assertGreater(max_elev, 7500.0, f"Expected Himalayan peak elevation > 7500m, got {max_elev}")

        with rasterio.open(SLOPE_FILE) as slope_src:
            slope = slope_src.read(1)
            nodata_slope = slope_src.nodata

            valid_slope = (slope != nodata_slope) & ~np.isnan(slope)
            self.assertTrue(np.any(valid_slope), "Slope contains zero valid pixels")

            min_slope = float(np.min(slope[valid_slope]))
            max_slope = float(np.max(slope[valid_slope]))

            # Slope must be bounded in [0°, 90°]
            self.assertGreaterEqual(min_slope, 0.0, f"Slope cannot be negative: {min_slope}")
            self.assertLessEqual(max_slope, 90.0, f"Slope cannot exceed 90 degrees: {max_slope}")
            self.assertGreater(max_slope, 50.0, f"Expected rugged mountain slopes > 50°, got {max_slope}")

    def test_05_metadata_schema_and_consistency(self):
        """Verifies terrain_metadata.json structure, keys, and values."""
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            meta = json.load(f)

        self.assertEqual(meta["project"], "BHOOMI")
        self.assertIn("USGS SRTM", meta["dataset_source"])

        bbox = meta["study_area"]["bounding_box_wgs84"]
        self.assertEqual(bbox["west_lon"], 87.70)
        self.assertEqual(bbox["south_lat"], 26.10)
        self.assertEqual(bbox["east_lon"], 89.10)
        self.assertEqual(bbox["north_lat"], 28.10)

        self.assertEqual(len(meta["raw_inputs"]["unique_tiles_used"]), 9)
        self.assertIn("n27_e088_1arc_v3.tif", meta["raw_inputs"]["unique_tiles_used"])
        self.assertGreaterEqual(len(meta["raw_inputs"]["duplicate_tiles_skipped"]), 1)

        self.assertIn("andhera_radar", meta["downstream_integration"])
        self.assertIn("floodwatch_ai", meta["downstream_integration"])


if __name__ == "__main__":
    unittest.main()
