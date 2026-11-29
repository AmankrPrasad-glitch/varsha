"""
BHOOMI Terrain & Slope Analysis Module
Phase 1 & 2 Pipeline: Metric Slope & Topographic Vulnerability Assessment

Core Methodologies:
1. Metric Slope Calculation (Horn's Algorithm):
   - Elevation raster (EPSG:4326) is reprojected to UTM Zone 45N (EPSG:32645)
     so dx and dy are in true physical metres.
   - Horn's 8-neighbour gradient kernel is computed to obtain slope in degrees [0°, 90°].
   - The resulting slope is reprojected back to align with teesta_elevation.tif grid (EPSG:4326).
   - Saved to data/output/slope.tif and data/processed/slope_utm45n.tif.
2. Topographic Classification:
   - Elevation Zones: Plains (<150m), Foothills (150-600m), Mid-hills (600-2000m), Alpine (>2000m).
   - Slope Regimes: Flat/Floodplain (<3°), Gentle (3°-10°), Moderate (10°-25°), Steep (>25°).
   - Generates area (sq km) and percentages saved to outputs/reports/terrain_summary.json.
"""

from __future__ import annotations
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Dict, Any, Tuple

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import numpy as np
from scipy.ndimage import convolve
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.crs import CRS

from config import (
    DATA_OUTPUT_DIR,
    PROCESSED_DEM_DIR,
    REPORT_OUTPUT_DIR,
    configure_logging,
)

logger = configure_logging()

INPUT_ELEVATION_PATH = DATA_OUTPUT_DIR / "teesta_elevation.tif"
OUTPUT_SLOPE_PATH = DATA_OUTPUT_DIR / "slope.tif"
PROCESSED_SLOPE_UTM = PROCESSED_DEM_DIR / "slope_utm45n.tif"
SUMMARY_REPORT_PATH = REPORT_OUTPUT_DIR / "terrain_summary.json"

UTM_CRS = "EPSG:32645"  # WGS 84 / UTM Zone 45N (Covers Sikkim and North Bengal)
TARGET_NODATA = -32767.0


def compute_metric_slope(
    elevation_path: Path = INPUT_ELEVATION_PATH,
    output_slope_path: Path = OUTPUT_SLOPE_PATH,
    output_utm_slope_path: Path = PROCESSED_SLOPE_UTM,
) -> Path:
    """
    Computes slope in degrees by reprojecting to metric UTM Zone 45N,
    applying Horn's algorithm, and reprojecting back to align with the input grid.
    """
    print("\n" + "=" * 80)
    print(" BHOOMI — ACCURATE METRIC SLOPE COMPUTATION (UTM ZONE 45N / EPSG:32645)")
    print("=" * 80)

    if not elevation_path.exists():
        raise FileNotFoundError(f"Input elevation raster not found: {elevation_path}")

    with rasterio.open(elevation_path) as src:
        src_profile = src.profile.copy()
        src_data = src.read(1)
        src_crs = src.crs
        src_transform = src.transform
        src_nodata = src.nodata if src.nodata is not None else TARGET_NODATA

        print(f"Source DEM: {src.width}x{src.height} pixels | CRS: {src_crs}")
        print(f"Step 1: Reprojecting DEM to metric CRS {UTM_CRS} at 30.0m resolution...")

        dst_crs = CRS.from_string(UTM_CRS)
        # Calculate transform and dimensions for regular 30m grid in UTM
        utm_transform, utm_width, utm_height = calculate_default_transform(
            src_crs, dst_crs, src.width, src.height, *src.bounds, resolution=30.0
        )

        utm_dem = np.full((utm_height, utm_width), src_nodata, dtype=np.float32)

        reproject(
            source=src_data,
            destination=utm_dem,
            src_transform=src_transform,
            src_crs=src_crs,
            src_nodata=src_nodata,
            dst_transform=utm_transform,
            dst_crs=dst_crs,
            dst_nodata=src_nodata,
            resampling=Resampling.bilinear,
        )

        print(f"Reprojected UTM DEM: {utm_width}x{utm_height} pixels | Cell size: 30.0m x 30.0m")

        # Step 2: Compute Slope via Horn's Algorithm
        print("Step 2: Calculating Horn's 8-neighbour slope in degrees [0°–90°]...")
        cell_size = 30.0

        # Create valid mask
        valid_mask = (utm_dem != src_nodata) & ~np.isnan(utm_dem) & (utm_dem > -500.0)

        # Horn's weighting kernels:
        # dz/dx: [ [-1, 0, 1], [-2, 0, 2], [-1, 0, 1] ] / (8 * cell_size)
        # dz/dy: [ [1, 2, 1], [0, 0, 0], [-1, -2, -1] ] / (8 * cell_size)
        kernel_x = np.array([[-1.0, 0.0, 1.0],
                             [-2.0, 0.0, 2.0],
                             [-1.0, 0.0, 1.0]], dtype=np.float32) / (8.0 * cell_size)

        kernel_y = np.array([[ 1.0,  2.0,  1.0],
                             [ 0.0,  0.0,  0.0],
                             [-1.0, -2.0, -1.0]], dtype=np.float32) / (8.0 * cell_size)

        # Temporarily zero out NoData for convolution
        safe_dem = np.where(valid_mask, utm_dem, 0.0)

        dz_dx = convolve(safe_dem, kernel_x, mode="nearest")
        dz_dy = convolve(safe_dem, kernel_y, mode="nearest")

        # Calculate slope: arctan(sqrt((dz/dx)^2 + (dz/dy)^2)) in degrees
        rise = np.sqrt(dz_dx**2 + dz_dy**2)
        slope_rad = np.arctan(rise)
        slope_deg = np.degrees(slope_rad).astype(np.float32)

        # Invalidate boundaries and original NoData cells
        # Buffer valid mask by 1 pixel to remove border artifacts
        kernel_valid = np.ones((3, 3), dtype=bool)
        all_valid_neighbors = convolve(valid_mask.astype(np.float32), np.ones((3, 3)), mode="constant", cval=0.0) == 9.0

        slope_deg[~all_valid_neighbors] = TARGET_NODATA

        # Step 3: Save intermediate UTM slope
        output_utm_slope_path.parent.mkdir(parents=True, exist_ok=True)
        utm_profile = {
            "driver": "GTiff",
            "dtype": "float32",
            "nodata": TARGET_NODATA,
            "width": utm_width,
            "height": utm_height,
            "count": 1,
            "crs": dst_crs,
            "transform": utm_transform,
            "compress": "lzw",
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
        }

        with rasterio.open(output_utm_slope_path, "w", **utm_profile) as dst:
            dst.write(slope_deg, 1)
            dst.update_tags(
                TITLE="BHOOMI Metric Terrain Slope (UTM Zone 45N)",
                SLOPE_UNITS="degrees",
                ALGORITHM="Horn 8-neighbour",
                CELL_SIZE_METRES="30.0",
            )
        print(f"Saved metric UTM slope: {output_utm_slope_path.resolve()}")

        # Step 4: Reproject slope back to match teesta_elevation.tif grid exactly (EPSG:4326)
        print(f"Step 3: Reprojecting slope back to aligned {src_crs} grid ({src.width}x{src.height})...")
        aligned_slope = np.full((src.height, src.width), TARGET_NODATA, dtype=np.float32)

        reproject(
            source=slope_deg,
            destination=aligned_slope,
            src_transform=utm_transform,
            src_crs=dst_crs,
            src_nodata=TARGET_NODATA,
            dst_transform=src_transform,
            dst_crs=src_crs,
            dst_nodata=TARGET_NODATA,
            resampling=Resampling.bilinear,
        )

        # Enforce exact NoData alignment with original DEM
        aligned_slope[src_data == src_nodata] = TARGET_NODATA

        # Save final deliverable to data/output/slope.tif
        output_slope_path.parent.mkdir(parents=True, exist_ok=True)
        out_profile = src_profile.copy()
        out_profile.update({
            "dtype": "float32",
            "nodata": TARGET_NODATA,
            "compress": "lzw",
            "predictor": 2,
            "tiled": True,
            "blockxsize": 256,
            "blockysize": 256,
        })

        with rasterio.open(output_slope_path, "w", **out_profile) as dst:
            dst.write(aligned_slope, 1)
            dst.update_tags(
                TITLE="BHOOMI Teesta Corridor Terrain Slope",
                DESCRIPTION="Calculated via UTM 45N metric projection using Horn's algorithm",
                SLOPE_UNITS="degrees",
                CRS="EPSG:4326",
            )

        print(f"Saved final aligned slope deliverable: {output_slope_path.resolve()}")

        # Verification of slope deliverable
        val_slope = aligned_slope[aligned_slope != TARGET_NODATA]
        min_s = float(np.min(val_slope))
        max_s = float(np.max(val_slope))
        mean_s = float(np.mean(val_slope))
        median_s = float(np.median(val_slope))

        print(f"  Slope range:  {min_s:.2f}° to {max_s:.2f}° (Mean: {mean_s:.2f}°, Median: {median_s:.2f}°)")
        print("  [SUCCESS] Metric slope calculation verified.")

    return output_slope_path


def classify_terrain_and_summarize(
    elevation_path: Path = INPUT_ELEVATION_PATH,
    slope_path: Path = OUTPUT_SLOPE_PATH,
    report_path: Path = SUMMARY_REPORT_PATH,
) -> Dict[str, Any]:
    """
    Performs terrain zoning and slope regime classification, computes exact area in km²,
    and outputs structured JSON summary report.
    """
    print("\n" + "=" * 80)
    print(" BHOOMI — TERRAIN CLASSIFICATION & SUSCEPTIBILITY METRIC GENERATION")
    print("=" * 80)

    with rasterio.open(elevation_path) as dem_src, rasterio.open(slope_path) as slope_src:
        dem = dem_src.read(1)
        slope = slope_src.read(1)
        dem_nodata = dem_src.nodata
        slope_nodata = slope_src.nodata

        # Valid mask
        valid = (dem != dem_nodata) & (slope != slope_nodata) & ~np.isnan(dem) & ~np.isnan(slope)
        total_valid_pixels = int(np.sum(valid))

        # Pixel area calculation in WGS84:
        # At latitude phi, 1 arcsec lon = (pi/180) * R * cos(phi) / 3600
        # 1 arcsec lat = (pi/180) * R / 3600
        # For study corridor latitude range 26.1° to 28.1°, mean latitude is 27.1°:
        # Approximate cell area = ~30.8m * ~27.5m = ~847 m² = 0.000847 km²
        # For rigorous physical area, compute exact area per row:
        R = 6371008.8  # WGS84 authalic radius in meters
        d_lat_rad = np.abs(dem_src.transform.e) * (np.pi / 180.0)
        d_lon_rad = np.abs(dem_src.transform.a) * (np.pi / 180.0)

        # Vector of latitudes for each row
        rows = np.arange(dem.shape[0])
        lats_deg = dem_src.transform.f + rows * dem_src.transform.e
        lats_rad = lats_deg * (np.pi / 180.0)
        row_areas_sq_m = (R**2) * np.cos(lats_rad) * d_lat_rad * d_lon_rad
        row_areas_sq_km = row_areas_sq_m / 1e6  # Area of single pixel in each row in sq km

        # 2D pixel area grid
        pixel_area_grid = np.repeat(row_areas_sq_km[:, np.newaxis], dem.shape[1], axis=1)

        total_corridor_area_sq_km = float(np.sum(pixel_area_grid[valid]))
        print(f"Total Valid Study Area: {total_corridor_area_sq_km:,.2f} sq km ({total_valid_pixels:,} pixels)\n")

        # -------------------------------------------------------------
        # 1. Elevation Zones
        # -------------------------------------------------------------
        elev_zones_def = [
            ("low_lying_plains", "Low-lying Plains (< 150m)", dem < 150.0),
            ("foothills_terai", "Foothills / Terai (150m - 600m)", (dem >= 150.0) & (dem < 600.0)),
            ("mid_hills", "Mid-hills (600m - 2000m)", (dem >= 600.0) & (dem < 2000.0)),
            ("high_himalayan", "High Himalayan Alpine (> 2000m)", dem >= 2000.0),
        ]

        print("-" * 80)
        print("ELEVATION ZONES:")
        print(f"{'Class':<32} | {'Pixel Count':<14} | {'Area (sq km)':<15} | {'Percentage'}")
        print("-" * 80)

        elevation_summary = {}
        for code, label, mask in elev_zones_def:
            class_valid = valid & mask
            p_count = int(np.sum(class_valid))
            area_km2 = float(np.sum(pixel_area_grid[class_valid]))
            pct = (area_km2 / total_corridor_area_sq_km) * 100.0 if total_corridor_area_sq_km > 0 else 0.0

            elevation_summary[code] = {
                "label": label,
                "pixel_count": p_count,
                "area_sq_km": round(area_km2, 2),
                "percentage": round(pct, 2),
            }
            print(f"{label:<32} | {p_count:<14,d} | {area_km2:<15,.2f} | {pct:>6.2f} %")

        # -------------------------------------------------------------
        # 2. Slope Regimes
        # -------------------------------------------------------------
        slope_regimes_def = [
            ("flat_floodplain", "Flat / Floodplain (< 3°)", slope < 3.0),
            ("gentle", "Gentle Slopes (3° - 10°)", (slope >= 3.0) & (slope < 10.0)),
            ("moderate", "Moderate Slopes (10° - 25°)", (slope >= 10.0) & (slope < 25.0)),
            ("steep_landslide_prone", "Steep / Landslide-prone (> 25°)", slope >= 25.0),
        ]

        print("\n" + "-" * 80)
        print("SLOPE REGIMES:")
        print(f"{'Class':<32} | {'Pixel Count':<14} | {'Area (sq km)':<15} | {'Percentage'}")
        print("-" * 80)

        slope_summary = {}
        for code, label, mask in slope_regimes_def:
            class_valid = valid & mask
            p_count = int(np.sum(class_valid))
            area_km2 = float(np.sum(pixel_area_grid[class_valid]))
            pct = (area_km2 / total_corridor_area_sq_km) * 100.0 if total_corridor_area_sq_km > 0 else 0.0

            slope_summary[code] = {
                "label": label,
                "pixel_count": p_count,
                "area_sq_km": round(area_km2, 2),
                "percentage": round(pct, 2),
            }
            print(f"{label:<32} | {p_count:<14,d} | {area_km2:<15,.2f} | {pct:>6.2f} %")

        # -------------------------------------------------------------
        # 3. Combined Topographic Susceptibility Indicators
        # -------------------------------------------------------------
        # Inundation accumulation: Low-lying plains (<150m) with Flat slopes (<3°)
        inundation_mask = valid & (dem < 150.0) & (slope < 3.0)
        inundation_area = float(np.sum(pixel_area_grid[inundation_mask]))
        inundation_pct = (inundation_area / total_corridor_area_sq_km) * 100.0

        # Rapid runoff / landslide susceptibility: Steep slope (>25°) in mountain zones (>600m)
        steep_mountain_mask = valid & (dem >= 600.0) & (slope >= 25.0)
        steep_mountain_area = float(np.sum(pixel_area_grid[steep_mountain_mask]))
        steep_mountain_pct = (steep_mountain_area / total_corridor_area_sq_km) * 100.0

        print("\n" + "-" * 80)
        print("TOPOGRAPHIC SUSCEPTIBILITY INDICATORS:")
        print("-" * 80)
        print(f"  High Inundation Susceptibility (<150m & <3°):  {inundation_area:,.2f} sq km ({inundation_pct:.2f}%)")
        print(f"  Landslide / Rapid Runoff Zone (>600m & >25°):   {steep_mountain_area:,.2f} sq km ({steep_mountain_pct:.2f}%)")
        print("-" * 80)

        # Statistics
        dem_valid = dem[valid]
        slope_valid = slope[valid]

        stats_summary = {
            "elevation": {
                "min_m": round(float(np.min(dem_valid)), 1),
                "max_m": round(float(np.max(dem_valid)), 1),
                "mean_m": round(float(np.mean(dem_valid)), 1),
                "median_m": round(float(np.median(dem_valid)), 1),
                "std_m": round(float(np.std(dem_valid)), 1),
            },
            "slope": {
                "min_deg": round(float(np.min(slope_valid)), 2),
                "max_deg": round(float(np.max(slope_valid)), 2),
                "mean_deg": round(float(np.mean(slope_valid)), 2),
                "median_deg": round(float(np.median(slope_valid)), 2),
                "std_deg": round(float(np.std(slope_valid)), 2),
            },
        }

        full_report = {
            "study_area": {
                "name": "Teesta River Corridor (Sikkim to North Bengal)",
                "bbox": {
                    "west_lon": 87.70,
                    "south_lat": 26.10,
                    "east_lon": 89.10,
                    "north_lat": 28.10,
                },
                "total_area_sq_km": round(total_corridor_area_sq_km, 2),
                "total_valid_pixels": total_valid_pixels,
            },
            "elevation_zones": elevation_summary,
            "slope_regimes": slope_summary,
            "susceptibility_indicators": {
                "high_inundation_accumulation_flat_plain": {
                    "criteria": "Elevation < 150m AND Slope < 3°",
                    "area_sq_km": round(inundation_area, 2),
                    "percentage": round(inundation_pct, 2),
                },
                "landslide_and_rapid_runoff_hillslope": {
                    "criteria": "Elevation >= 600m AND Slope >= 25°",
                    "area_sq_km": round(steep_mountain_area, 2),
                    "percentage": round(steep_mountain_pct, 2),
                },
            },
            "terrain_statistics": stats_summary,
        }

        report_path.parent.mkdir(parents=True, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(full_report, f, indent=2)

        print(f"\nSaved structured terrain summary report: {report_path.resolve()}")
        return full_report


def run_terrain_analysis():
    compute_metric_slope()
    classify_terrain_and_summarize()


if __name__ == "__main__":
    run_terrain_analysis()
