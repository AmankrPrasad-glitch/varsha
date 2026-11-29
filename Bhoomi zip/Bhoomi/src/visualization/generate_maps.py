"""
BHOOMI Cartographic Visualization Engine
Phase 1 & 2 Pipeline: Publication-Grade Topographic & Slope Visualizations

Generates:
1. outputs/maps/elevation_preview.png:
   - Panel 1: Teesta Corridor Elevation Map with shaded relief (hillshade overlay),
     elevation colorbar in metres, geographic coordinates, and key corridor markers.
   - Panel 2: Terrain Slope Map in degrees highlighting flat floodplains vs. steep gorge slopes.
2. outputs/maps/terrain_classification.png:
   - Elevation Zoning & Topographic Susceptibility Map (Low-lying plains vs. Steep hillslope zones).
"""

from __future__ import annotations
import os
import sys
import tempfile
from pathlib import Path
from typing import Tuple

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())

import numpy as np
import matplotlib
matplotlib.use("Agg")  # Non-interactive headless backend
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, ListedColormap, BoundaryNorm
import matplotlib.patches as mpatches
import rasterio

from config import DATA_OUTPUT_DIR, MAP_OUTPUT_DIR, configure_logging

logger = configure_logging()

ELEVATION_TIF = DATA_OUTPUT_DIR / "teesta_elevation.tif"
SLOPE_TIF = DATA_OUTPUT_DIR / "slope.tif"
ELEVATION_PREVIEW_PNG = MAP_OUTPUT_DIR / "elevation_preview.png"
CLASSIFICATION_PNG = MAP_OUTPUT_DIR / "terrain_classification.png"


def generate_publication_maps(
    elevation_path: Path = ELEVATION_TIF,
    slope_path: Path = SLOPE_TIF,
    preview_output: Path = ELEVATION_PREVIEW_PNG,
    classification_output: Path = CLASSIFICATION_PNG,
):
    """Generates all publication-grade cartographic maps."""
    print("\n" + "=" * 80)
    print(" BHOOMI — GENERATING PUBLICATION-GRADE CARTOGRAPHIC MAPS")
    print("=" * 80)

    preview_output.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(elevation_path) as dem_src, rasterio.open(slope_path) as slope_src:
        bounds = dem_src.bounds
        extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]

        # Decimate reading for smooth, responsive 300 DPI rendering (step=3 -> ~1680x2400)
        step = 3
        dem = dem_src.read(1)[::step, ::step].astype(np.float32)
        slope = slope_src.read(1)[::step, ::step].astype(np.float32)
        dem_nodata = dem_src.nodata
        slope_nodata = slope_src.nodata

        # Mask invalid pixels
        valid_dem = (dem != dem_nodata) & (dem > -500.0) & ~np.isnan(dem)
        valid_slope = (slope != slope_nodata) & (slope >= 0.0) & ~np.isnan(slope)

        # -----------------------------------------------------------------
        # MAP 1: Two-Panel Elevation Relief & Slope Map
        # -----------------------------------------------------------------
        print(f"Rendering 2-panel elevation & slope map to {preview_output.name}...")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 12), dpi=300, facecolor="#0e1117")

        # Title block
        fig.suptitle(
            "BHOOMI — Teesta River Corridor Terrain Intelligence\n"
            "Digital Elevation Model (SRTM 30m) & Metric Slope Analysis (Sikkim to North Bengal)",
            fontsize=18,
            fontweight="bold",
            color="#ffffff",
            y=0.96,
        )

        # 1. Panel 1: Elevation with Hillshade
        ls = LightSource(azdeg=315, altdeg=45)
        # Normalize dem for hillshading
        clean_dem = np.where(valid_dem, dem, np.nan)
        # Fill nan with min for continuous shading
        shade_input = np.where(valid_dem, dem, np.nanmin(dem[valid_dem]))
        rgb_shaded = ls.shade(
            shade_input,
            cmap=plt.cm.terrain,
            blend_mode="overlay",
            vert_exag=1.2,
            vmin=0,
            vmax=8000,
        )
        # Apply alpha mask for NoData areas
        rgb_shaded[~valid_dem] = [0.05, 0.07, 0.09, 1.0]

        im1 = ax1.imshow(rgb_shaded, extent=extent, origin="upper")
        ax1.set_title("Panel A: Elevation & Shaded Relief (Metres)", fontsize=14, fontweight="bold", color="#ffffff", pad=12)
        ax1.set_xlabel("Longitude (°E)", fontsize=11, color="#d0d0d0")
        ax1.set_ylabel("Latitude (°N)", fontsize=11, color="#d0d0d0")
        ax1.tick_params(colors="#d0d0d0", labelsize=10)
        ax1.grid(color="#ffffff", alpha=0.15, linestyle="--", linewidth=0.6)

        # Add key geographical labels for rescue context
        key_locations = [
            (88.43, 26.72, "Siliguri Plains (~120m)"),
            (88.62, 27.06, "Kalimpong Foothills (~1,250m)"),
            (88.61, 27.33, "Gangtok Gorge (~1,650m)"),
            (88.64, 27.60, "Chungthang Basin (~1,790m)"),
            (88.15, 27.70, "Kangchenjunga (8,586m)"),
        ]
        for lon, lat, text in key_locations:
            if bounds.left <= lon <= bounds.right and bounds.bottom <= lat <= bounds.top:
                ax1.plot(lon, lat, marker="^", color="#ffeb3b", markersize=6)
                ax1.annotate(
                    f" {text}",
                    (lon, lat),
                    color="#ffffff",
                    fontsize=8.5,
                    fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="#1a2332", alpha=0.8, edgecolor="#4a5568"),
                )

        # Colorbar for Panel 1 (using dummy scalar mappable)
        sm1 = plt.cm.ScalarMappable(cmap=plt.cm.terrain, norm=plt.Normalize(vmin=0, vmax=8000))
        cbar1 = fig.colorbar(sm1, ax=ax1, orientation="horizontal", pad=0.08, shrink=0.85)
        cbar1.set_label("Elevation above sea level (metres)", color="#d0d0d0", fontsize=10.5)
        cbar1.ax.tick_params(colors="#d0d0d0", labelsize=9)

        # 2. Panel 2: Terrain Slope Map
        clean_slope = np.where(valid_slope, slope, np.nan)
        im2 = ax2.imshow(
            clean_slope,
            extent=extent,
            origin="upper",
            cmap="inferno",
            vmin=0,
            vmax=60,
        )
        ax2.set_title("Panel B: Terrain Slope (Degrees)", fontsize=14, fontweight="bold", color="#ffffff", pad=12)
        ax2.set_xlabel("Longitude (°E)", fontsize=11, color="#d0d0d0")
        ax2.set_ylabel("Latitude (°N)", fontsize=11, color="#d0d0d0")
        ax2.tick_params(colors="#d0d0d0", labelsize=10)
        ax2.grid(color="#ffffff", alpha=0.15, linestyle="--", linewidth=0.6)

        # Annotate slope hazard regimes
        ax2.text(
            0.03, 0.05,
            "• Flat Plains (< 3°): Riverine Flood Accumulation Risk\n"
            "• Moderate (10°-25°): Mountain Agricultural Slopes\n"
            "• Steep (> 25°): High-velocity Runoff & Landslide Isolation Hazard",
            transform=ax2.transAxes,
            fontsize=9.5,
            color="#ffffff",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="#1e1e24", alpha=0.9, edgecolor="#ff5722"),
        )

        cbar2 = fig.colorbar(im2, ax=ax2, orientation="horizontal", pad=0.08, shrink=0.85)
        cbar2.set_label("Terrain Slope (degrees, Horn's metric algorithm)", color="#d0d0d0", fontsize=10.5)
        cbar2.ax.tick_params(colors="#d0d0d0", labelsize=9)

        plt.subplots_adjust(top=0.88, bottom=0.12, left=0.06, right=0.94, wspace=0.18)
        fig.savefig(preview_output, dpi=300, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        print(f"Saved: {preview_output.resolve()}")

        # -----------------------------------------------------------------
        # MAP 2: Terrain Classification & Susceptibility Zoning
        # -----------------------------------------------------------------
        print(f"Rendering terrain classification map to {classification_output.name}...")
        fig2, ax = plt.subplots(figsize=(12, 14), dpi=300, facecolor="#0e1117")

        fig2.suptitle(
            "BHOOMI — Teesta River Corridor Topographic Susceptibility Zoning\n"
            "Elevation Tiers & Flood/Landslide Terrain Indicators",
            fontsize=16,
            fontweight="bold",
            color="#ffffff",
            y=0.95,
        )

        # Classification raster:
        # 0: NoData / Outside
        # 1: Low-lying Plain & Flat (<150m & <3°) -> High Inundation Susceptibility
        # 2: Low-lying Plains General (<150m)
        # 3: Foothills / Terai (150m - 600m)
        # 4: Mid-hills (600m - 2000m)
        # 5: High Alpine & Steep (>2000m or >25°) -> Landslide / GLOF Runoff Zone
        class_grid = np.zeros_like(dem, dtype=np.uint8)
        class_grid[valid_dem & (dem < 150.0)] = 2
        class_grid[valid_dem & valid_slope & (dem < 150.0) & (slope < 3.0)] = 1
        class_grid[valid_dem & (dem >= 150.0) & (dem < 600.0)] = 3
        class_grid[valid_dem & (dem >= 600.0) & (dem < 2000.0)] = 4
        class_grid[valid_dem & (dem >= 2000.0)] = 5
        # Highlight extreme slopes (>25°) in mountain zones
        class_grid[valid_dem & valid_slope & (dem >= 600.0) & (slope >= 25.0)] = 6

        cmap_colors = [
            "#0e1117",  # 0: Background
            "#00b4d8",  # 1: High Inundation Accumulation (<150m & <3°)
            "#90e0ef",  # 2: Plains (<150m)
            "#a7c957",  # 3: Foothills / Terai (150-600m)
            "#e09f3e",  # 4: Mid-hills (600-2000m)
            "#9e2a2b",  # 5: High Alpine (>2000m)
            "#d00000",  # 6: Steep Mountain Slopes (>600m & >25°) - Landslide/Runoff
        ]
        custom_cmap = ListedColormap(cmap_colors)
        bounds_norm = [0, 1, 2, 3, 4, 5, 6, 7]
        norm = BoundaryNorm(bounds_norm, custom_cmap.N)

        im = ax.imshow(class_grid, extent=extent, origin="upper", cmap=custom_cmap, norm=norm)
        ax.set_title("Zonal Stratification: North Bengal Plains to Sikkim Himalayas", fontsize=12, color="#d0d0d0", pad=10)
        ax.set_xlabel("Longitude (°E)", fontsize=11, color="#d0d0d0")
        ax.set_ylabel("Latitude (°N)", fontsize=11, color="#d0d0d0")
        ax.tick_params(colors="#d0d0d0", labelsize=10)
        ax.grid(color="#ffffff", alpha=0.15, linestyle="--", linewidth=0.6)

        legend_patches = [
            mpatches.Patch(color="#00b4d8", label="High Inundation Susceptibility (<150m & <3° Flat Plain)"),
            mpatches.Patch(color="#90e0ef", label="Low-lying Plains General (<150m)"),
            mpatches.Patch(color="#a7c957", label="Foothills / Terai (150m – 600m)"),
            mpatches.Patch(color="#e09f3e", label="Mid-hills & Valleys (600m – 2000m)"),
            mpatches.Patch(color="#9e2a2b", label="High Himalayan Alpine (>2000m)"),
            mpatches.Patch(color="#d00000", label="Steep Slopes (>25° in Mountains): Landslide & Isolation Risk"),
        ]
        ax.legend(
            handles=legend_patches,
            loc="lower left",
            fontsize=9.5,
            facecolor="#1e1e24",
            edgecolor="#4a5568",
            labelcolor="#ffffff",
            framealpha=0.95,
        )

        plt.subplots_adjust(top=0.90, bottom=0.08, left=0.08, right=0.92)
        fig2.savefig(classification_output, dpi=300, bbox_inches="tight", facecolor=fig2.get_facecolor())
        plt.close(fig2)
        print(f"Saved: {classification_output.resolve()}")

    print("=" * 80)
    print(" CARTOGRAPHIC MAP GENERATION COMPLETED SUCCESSFULLY")
    print("=" * 80)


if __name__ == "__main__":
    generate_publication_maps()
