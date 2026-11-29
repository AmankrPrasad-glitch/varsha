"""
BHOOMI DEM Preprocessing Module
Phase 1: Data Processing Foundation

Provides enterprise-grade raster preprocessing for SRTM Digital Elevation Models:
- Ingestion of single or multiple adjacent SRTM GeoTIFF tiles.
- Seamless raster merging / mosaicing.
- Safe NoData handling (preserves voids with explicit sentinels, strictly avoiding zero-fill corruption).
- Boundary clipping / cropping by bounding box or vector geometries.
- Metric elevation preservation (meters).
- Cloud-optimized GeoTIFF output with LZW compression and block tiling.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any, Union
import logging
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np

try:
    import rasterio
    from rasterio.merge import merge
    from rasterio.mask import mask
    from rasterio.crs import CRS
    from shapely.geometry import box, mapping, shape
except ImportError:
    rasterio = None
    merge = None
    mask = None
    CRS = None
    box = None
    mapping = None
    shape = None

from config import (
    DEFAULT_CRS,
    SRTM_DEFAULT_NODATA,
    ELEVATION_UNITS,
    PROCESSED_DEM_DIR,
    GEOTIFF_DEFAULT_PROFILE,
    configure_logging,
)
from src.data_collection.dem_validator import validate_dem_file, detect_dem_files

logger = configure_logging()


class DEMPreprocessor:
    """
    Orchestrates the ingestion, merging, void-safe masking, cropping,
    and output serialization of SRTM DEM rasters.
    """

    def __init__(
        self,
        target_crs: str = DEFAULT_CRS,
        nodata_val: float = SRTM_DEFAULT_NODATA,
        output_dir: Path = PROCESSED_DEM_DIR,
    ):
        """
        Initializes the preprocessor.

        Args:
            target_crs: Target coordinate reference system (default EPSG:4326).
            nodata_val: Explicit NoData sentinel value.
            output_dir: Target directory for writing processed GeoTIFF files.
        """
        self.target_crs = target_crs
        self.nodata_val = nodata_val
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _verify_dependencies(self) -> None:
        """Verifies that mandatory geospatial packages are imported."""
        missing = []
        if rasterio is None:
            missing.append("rasterio")
        if np is None:
            missing.append("numpy")
        if box is None:
            missing.append("shapely")

        if missing:
            raise ImportError(
                f"Missing required geospatial dependencies: {', '.join(missing)}. "
                f"Please install them via 'pip install -r requirements.txt'."
            )

    def process(
        self,
        input_paths: Union[Path, List[Path]],
        output_filename: str,
        bbox: Optional[Tuple[float, float, float, float]] = None,
        crop_geometry: Optional[Union[Dict[str, Any], Any]] = None,
    ) -> Path:
        """
        Main pipeline execution method.

        Steps:
        1. Validates input file(s).
        2. Mosaics / merges tiles if multiple inputs are provided.
        3. Crops to study area bounding box or vector polygon (if configured).
        4. Verifies NoData values are safely preserved without zero-substitution.
        5. Writes the resulting raster to GeoTIFF with tags and metadata.

        Args:
            input_paths: Single Path or list of Paths to raw SRTM GeoTIFF tiles.
            output_filename: Name of the output GeoTIFF (e.g. 'teesta_dem_processed.tif').
            bbox: Optional bounding box (min_lon, min_lat, max_lon, max_lat) in WGS 84.
            crop_geometry: Optional GeoJSON-like dict or Shapely geometry to clip the raster.

        Returns:
            Path to the saved processed GeoTIFF file.
        """
        self._verify_dependencies()

        if isinstance(input_paths, (str, Path)):
            input_paths = [Path(input_paths)]
        else:
            input_paths = [Path(p) for p in input_paths]

        if not input_paths:
            raise ValueError("No input DEM file paths provided to preprocessor.")

        logger.info(f"Starting DEM preprocessing pipeline for {len(input_paths)} input file(s)...")

        # Step 1: Pre-validation of input files
        for p in input_paths:
            val_res = validate_dem_file(p, expected_crs=self.target_crs)
            if not val_res.exists:
                raise FileNotFoundError(f"Input DEM file not found: {p}")
            if not val_res.is_valid:
                logger.warning(
                    f"Input DEM file {p.name} has validation warnings/errors: {val_res.errors + val_res.warnings}"
                )

        # Step 2: Open datasets and merge if multiple, or read single
        opened_datasets = []
        try:
            for p in input_paths:
                src = rasterio.open(p)
                opened_datasets.append(src)

            if len(opened_datasets) == 1:
                # Single tile workflow
                primary_src = opened_datasets[0]
                mosaic_data = primary_src.read(1)
                mosaic_transform = primary_src.transform
                mosaic_crs = primary_src.crs
                mosaic_profile = primary_src.profile.copy()
            else:
                # Multi-tile merge workflow
                logger.info(f"Merging {len(opened_datasets)} adjacent SRTM tiles...")
                # Note: rasterio.merge ensures NoData sentinel is respected during union
                mosaic_arr, mosaic_transform = merge(
                    opened_datasets,
                    nodata=self.nodata_val,
                )
                mosaic_data = mosaic_arr[0]  # First band
                mosaic_crs = opened_datasets[0].crs
                mosaic_profile = opened_datasets[0].profile.copy()

        finally:
            for ds in opened_datasets:
                ds.close()

        # Step 3: Handle NoData values safely
        # CRITICAL GIS RULE: We DO NOT replace missing elevation values with zero!
        # Zero meters represents mean sea level. Zero-filling voids corrupts flood-depression modeling.
        # Instead, we preserve the explicit NoData sentinel (-32768.0).
        void_mask = (mosaic_data == self.nodata_val) | np.isnan(mosaic_data) | (mosaic_data < -500.0)
        void_count = int(np.sum(void_mask))
        total_pixels = mosaic_data.size
        void_pct = round((void_count / total_pixels) * 100.0, 2) if total_pixels > 0 else 0.0

        if void_count > 0:
            logger.info(
                f"Safe NoData preservation: {void_count} void pixels ({void_pct}%) identified. "
                f"Preserving explicit NoData sentinel ({self.nodata_val}), NOT substituting with zero."
            )
            # Ensure all invalid/void pixels strictly equal the sentinel
            mosaic_data = np.where(void_mask, self.nodata_val, mosaic_data)

        # Step 4: Crop to study area boundary if configured
        cropped_data = mosaic_data
        cropped_transform = mosaic_transform

        if bbox is not None:
            minx, miny, maxx, maxy = bbox
            logger.info(f"Cropping DEM to bounding box: min=({minx}, {miny}), max=({maxx}, {maxy})")
            crop_geom = box(minx, miny, maxx, maxy)
            cropped_data, cropped_transform = self._crop_array(
                mosaic_data, mosaic_transform, mosaic_crs, [mapping(crop_geom)]
            )
        elif crop_geometry is not None:
            logger.info("Cropping DEM using provided vector geometry...")
            geom_list = [crop_geometry] if not isinstance(crop_geometry, list) else crop_geometry
            # Convert shapely geometry if needed
            geom_mappings = [
                mapping(g) if hasattr(g, "__geo_interface__") or not isinstance(g, dict) else g
                for g in geom_list
            ]
            cropped_data, cropped_transform = self._crop_array(
                mosaic_data, mosaic_transform, mosaic_crs, geom_mappings
            )
        else:
            logger.info("No study area crop boundary specified. Preserving full raster extent.")

        # Step 5: Save processed output GeoTIFF
        output_path = self.output_dir / output_filename

        # Build output profile
        out_profile = GEOTIFF_DEFAULT_PROFILE.copy()
        out_profile.update({
            "height": cropped_data.shape[0],
            "width": cropped_data.shape[1],
            "count": 1,
            "dtype": str(cropped_data.dtype),
            "crs": mosaic_crs if mosaic_crs else CRS.from_string(self.target_crs),
            "transform": cropped_transform,
            "nodata": self.nodata_val,
        })

        logger.info(f"Writing processed DEM to GeoTIFF: {output_path}")
        with rasterio.open(output_path, "w", **out_profile) as dst:
            dst.write(cropped_data, 1)
            # Write geospatial and lineage tags
            dst.update_tags(
                TITLE="BHOOMI Processed DEM",
                DESCRIPTION="SRTM Digital Elevation Model Preprocessed for Terrain Intelligence",
                ELEVATION_UNITS=ELEVATION_UNITS,
                NODATA_HANDLING="Preserved Sentinel (-32768) - No Zero-Fill",
                TILE_COUNT=str(len(input_paths)),
            )

        logger.info(f"Successfully generated processed DEM: {output_path} ({cropped_data.shape[1]}x{cropped_data.shape[0]})")
        return output_path

    def _crop_array(
        self,
        data: np.ndarray,
        transform: Any,
        crs: Any,
        geom_mappings: List[Dict[str, Any]],
    ) -> Tuple[np.ndarray, Any]:
        """
        Clips an in-memory 2D raster array using vector geometry mappings.
        """
        import rasterio.io
        mem_profile = {
            "driver": "MEM",
            "height": data.shape[0],
            "width": data.shape[1],
            "count": 1,
            "dtype": str(data.dtype),
            "crs": crs,
            "transform": transform,
            "nodata": self.nodata_val,
        }

        with rasterio.io.MemoryFile() as memfile:
            with memfile.open(**mem_profile) as mem_ds:
                mem_ds.write(data, 1)
                cropped_arr, out_transform = mask(
                    mem_ds,
                    geom_mappings,
                    crop=True,
                    nodata=self.nodata_val,
                )
                return cropped_arr[0], out_transform


def preprocess_srtm_tiles(
    input_paths: Union[Path, List[Path]],
    output_filename: str = "processed_dem.tif",
    bbox: Optional[Tuple[float, float, float, float]] = None,
) -> Path:
    """Convenience functional wrapper for DEMPreprocessor."""
    preprocessor = DEMPreprocessor()
    return preprocessor.process(
        input_paths=input_paths,
        output_filename=output_filename,
        bbox=bbox,
    )


if __name__ == "__main__":
    from config import RAW_SRTM_DIR, PROCESSED_DEM_DIR

    logger.info("Running standalone DEM Preprocessor...")
    raw_files = detect_dem_files(RAW_SRTM_DIR)
    if not raw_files:
        print(f"\n[DEM Preprocessor] No raw SRTM files found in {RAW_SRTM_DIR}.")
        print("Ready for ingestion when SRTM GeoTIFF files are available.\n")
    else:
        out = preprocess_srtm_tiles(raw_files, "bhoomi_study_dem.tif")
        print(f"Processed raster generated at: {out}")
