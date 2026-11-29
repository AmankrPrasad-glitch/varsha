"""
BHOOMI Metadata Generation Module
Phase 1: Data Processing Foundation

Generates standardized, audit-ready JSON metadata for preprocessed DEM rasters:
- Input tile lineage & source dataset tracking.
- Spatial reference system (CRS) & bounding box.
- Raster dimensions & spatial resolution.
- Elevation units & NoData definitions.
- Terrain statistical profile (min, max, mean, std deviation).
- ISO-8601 UTC processing timestamps.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
import json
import logging
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    import numpy as np
except ImportError:
    np = None

try:
    import rasterio
except ImportError:
    rasterio = None

from config import (
    DEFAULT_CRS,
    SRTM_DEFAULT_NODATA,
    ELEVATION_UNITS,
    METADATA_OUTPUT_DIR,
    configure_logging,
)

logger = configure_logging()

DEFAULT_SOURCE_DATASET = "NASA SRTM 1 Arc-Second Global (30m DEM)"


@dataclass
class DEMMetadata:
    """Standardized metadata schema for BHOOMI DEM outputs."""
    input_filenames: List[str]
    source_dataset: str
    crs: str
    resolution: Dict[str, float]
    raster_dimensions: Dict[str, int]
    elevation_units: str
    nodata_value: float
    processing_date: str
    output_filename: str
    bounds: Dict[str, float]
    elevation_stats: Dict[str, Any]
    processing_parameters: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary."""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Serialize metadata to formatted JSON string."""
        return json.dumps(self.to_dict(), indent=indent)


class MetadataGenerator:
    """Extracts spatial attributes and terrain statistics to produce JSON metadata."""

    def __init__(self, output_dir: Path = METADATA_OUTPUT_DIR):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        processed_raster_path: Path,
        input_filenames: Optional[List[str]] = None,
        source_dataset: str = DEFAULT_SOURCE_DATASET,
        custom_metadata_filename: Optional[str] = None,
        extra_params: Optional[Dict[str, Any]] = None,
    ) -> Path:
        """
        Extracts metadata from processed GeoTIFF and writes JSON artifact.

        Args:
            processed_raster_path: Path to the generated GeoTIFF DEM.
            input_filenames: List of original raw input filenames (e.g. ['N26E088.tif']).
            source_dataset: Source descriptor for the DEM data.
            custom_metadata_filename: Optional custom JSON file name.
            extra_params: Optional extra processing parameters to include.

        Returns:
            Path to the saved JSON metadata file.
        """
        processed_raster_path = Path(processed_raster_path)
        if not processed_raster_path.exists():
            raise FileNotFoundError(f"Processed DEM raster not found: {processed_raster_path}")

        if input_filenames is None:
            input_filenames = [processed_raster_path.name]

        logger.info(f"Generating metadata for processed DEM: {processed_raster_path.name}")

        # Default fallback values if rasterio is unavailable
        crs_str = DEFAULT_CRS
        res_dict = {"x_resolution": 0.0, "y_resolution": 0.0}
        dims_dict = {"width": 0, "height": 0, "bands": 1}
        bounds_dict = {"left": 0.0, "bottom": 0.0, "right": 0.0, "top": 0.0}
        nodata_val = SRTM_DEFAULT_NODATA
        stats_dict: Dict[str, Any] = {
            "min_elevation_m": None,
            "max_elevation_m": None,
            "mean_elevation_m": None,
            "std_elevation_m": None,
            "valid_pixels": 0,
            "nodata_pixels": 0,
        }

        if rasterio is not None:
            with rasterio.open(processed_raster_path) as src:
                crs_str = src.crs.to_string() if src.crs else "Unknown"
                res_dict = {
                    "x_resolution": abs(float(src.transform.a)),
                    "y_resolution": abs(float(src.transform.e)),
                }
                dims_dict = {
                    "width": int(src.width),
                    "height": int(src.height),
                    "bands": int(src.count),
                }
                bounds_dict = {
                    "left": round(float(src.bounds.left), 6),
                    "bottom": round(float(src.bounds.bottom), 6),
                    "right": round(float(src.bounds.right), 6),
                    "top": round(float(src.bounds.top), 6),
                }
                if src.nodata is not None:
                    nodata_val = float(src.nodata)

                # Compute elevation statistics if numpy is available
                if np is not None:
                    data = src.read(1)
                    is_nodata = (data == nodata_val) | np.isnan(data) | np.isinf(data)
                    valid_data = data[~is_nodata]

                    nodata_count = int(np.sum(is_nodata))
                    valid_count = int(valid_data.size)

                    if valid_count > 0:
                        stats_dict = {
                            "min_elevation_m": round(float(np.min(valid_data)), 2),
                            "max_elevation_m": round(float(np.max(valid_data)), 2),
                            "mean_elevation_m": round(float(np.mean(valid_data)), 2),
                            "std_elevation_m": round(float(np.std(valid_data)), 2),
                            "valid_pixels": valid_count,
                            "nodata_pixels": nodata_count,
                        }
                    else:
                        stats_dict["nodata_pixels"] = nodata_count

        processing_date = datetime.now(timezone.utc).isoformat()

        metadata_obj = DEMMetadata(
            input_filenames=input_filenames,
            source_dataset=source_dataset,
            crs=crs_str,
            resolution=res_dict,
            raster_dimensions=dims_dict,
            elevation_units=ELEVATION_UNITS,
            nodata_value=nodata_val,
            processing_date=processing_date,
            output_filename=processed_raster_path.name,
            bounds=bounds_dict,
            elevation_stats=stats_dict,
            processing_parameters=extra_params or {
                "compression": "lzw",
                "tiling": True,
                "void_handling": "preserved_sentinel_nodata",
            },
        )

        # Output JSON filename
        if custom_metadata_filename:
            json_name = custom_metadata_filename
        else:
            json_name = f"{processed_raster_path.stem}_metadata.json"

        output_json_path = self.output_dir / json_name

        with open(output_json_path, "w", encoding="utf-8") as f:
            f.write(metadata_obj.to_json(indent=2))

        logger.info(f"Saved metadata report to: {output_json_path}")
        return output_json_path


def generate_metadata_for_dem(
    processed_raster_path: Path,
    input_filenames: Optional[List[str]] = None,
    output_dir: Path = METADATA_OUTPUT_DIR,
) -> Path:
    """Convenience functional wrapper for MetadataGenerator."""
    generator = MetadataGenerator(output_dir=output_dir)
    return generator.generate(
        processed_raster_path=processed_raster_path,
        input_filenames=input_filenames,
    )


if __name__ == "__main__":
    from config import PROCESSED_DEM_DIR, METADATA_OUTPUT_DIR

    logger.info("Running standalone Metadata Generator...")
    processed_tifs = list(PROCESSED_DEM_DIR.glob("*.tif"))
    if not processed_tifs:
        print(f"\n[Metadata Generator] No processed GeoTIFF files found in {PROCESSED_DEM_DIR}.")
        print("Run preprocessing first when SRTM tiles are available.\n")
    else:
        meta_file = generate_metadata_for_dem(processed_tifs[0])
        print(f"Generated metadata at: {meta_file}")
