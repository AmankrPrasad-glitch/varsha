"""
BHOOMI DEM Preprocessing Entrypoint
Phase 1: Data Processing Foundation

Wraps DEMPreprocessor for pipeline execution and backward compatibility.
"""

from pathlib import Path
from typing import Optional, List, Union, Tuple
import sys

# Ensure root is in path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.preprocessing.dem_preprocessor import DEMPreprocessor, preprocess_srtm_tiles
from src.preprocessing.metadata_generator import generate_metadata_for_dem
from config import RAW_SRTM_DIR, PROCESSED_DEM_DIR, DEFAULT_CRS, configure_logging

logger = configure_logging()


def process_dem(
    input_paths: Union[Path, List[Path]],
    output_filename: str = "bhoomi_dem_processed.tif",
    target_crs: str = DEFAULT_CRS,
    bbox: Optional[Tuple[float, float, float, float]] = None,
    generate_metadata: bool = True,
) -> Path:
    """Preprocesses one or more raw SRTM DEM tiles into an analysis-ready GeoTIFF.

    Args:
        input_paths: Single or list of raw SRTM GeoTIFF paths.
        output_filename: Destination filename in data/processed/.
        target_crs: Expected / target CRS (default EPSG:4326).
        bbox: Optional bounding box (min_lon, min_lat, max_lon, max_lat) in WGS 84.
        generate_metadata: Whether to automatically generate a JSON metadata report.

    Returns:
        Path to processed GeoTIFF file.
    """
    preprocessor = DEMPreprocessor(target_crs=target_crs, output_dir=PROCESSED_DEM_DIR)
    processed_raster = preprocessor.process(
        input_paths=input_paths,
        output_filename=output_filename,
        bbox=bbox,
    )

    if generate_metadata:
        filenames = [Path(p).name for p in ([input_paths] if isinstance(input_paths, (str, Path)) else input_paths)]
        generate_metadata_for_dem(processed_raster, input_filenames=filenames)

    return processed_raster


if __name__ == "__main__":
    from src.data_collection.dem_validator import detect_dem_files

    raw_files = detect_dem_files(RAW_SRTM_DIR)
    if not raw_files:
        print(f"No raw SRTM files detected in {RAW_SRTM_DIR}. Ready for input data.")
    else:
        out = process_dem(raw_files)
        print(f"DEM preprocessing complete. Output: {out}")
