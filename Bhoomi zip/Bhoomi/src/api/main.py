"""
BHOOMI REST API & Interactive Terrain Simulation Microservice
Phase 5: Downstream Integration Gateway & Inundation Simulation Dashboard

Exposes:
- GET  /: Interactive Dark-Mode Simulation Dashboard (HTML/Canvas).
- GET  /simulator: Direct route to Interactive Simulation Dashboard.
- GET  /simulation/grid: Downsampled 504x720 elevation & slope arrays for 60 FPS simulation.
- GET  /health: System status, raster grid (5040x7200), CRS (EPSG:4326), and bounds.
- GET  /terrain/point: Full 30m resolution bare-earth elevation, slope, and terrain indicators.
- POST /terrain/batch: Batch multi-coordinate evaluation with relative relief differentials.
- GET  /terrain/metadata: Full dataset lineage and corridor statistics.
"""

from __future__ import annotations
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.api.terrain_service import (
    get_terrain_service,
    OutOfBoundsCoordinateError,
    TEESTA_BBOX,
)
from src.visualization.sim_grid import generate_or_load_sim_grid
from config import REPORT_OUTPUT_DIR

STATIC_DIR = PROJECT_ROOT / "src" / "visualization" / "static"
INDEX_HTML = STATIC_DIR / "index.html"
ISOLATION_JSON = REPORT_OUTPUT_DIR / "isolation_ranking.json"

app = FastAPI(
    title="BHOOMI Terrain Intelligence & Simulation API",
    description=(
        "Downstream Integration Microservice & Inundation Sensitivity Simulator providing "
        "bare-earth elevation, metric slope gradients, and topographic susceptibility indicators "
        "for the Teesta River corridor (Sikkim to North Bengal)."
    ),
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Mount static folder if it exists
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory cache for fast simulation grid serving
_cached_sim_grid: Optional[Dict[str, Any]] = None


# -----------------------------------------------------------------------------
# Request & Response Pydantic Schemas
# -----------------------------------------------------------------------------
class CoordinateItem(BaseModel):
    lat: float = Field(..., description="Latitude in decimal degrees")
    lon: float = Field(..., description="Longitude in decimal degrees")
    name: Optional[str] = Field(None, description="Optional identifier/settlement name")


class BatchQueryRequest(BaseModel):
    points: List[CoordinateItem] = Field(
        ...,
        description="List of coordinates to sample across the Teesta corridor",
    )
    window_radius: int = Field(8, description="Radius in pixels for local relief analysis (~30m/pixel)", ge=1, le=32)


# -----------------------------------------------------------------------------
# Frontend Interactive Simulator Routes
# -----------------------------------------------------------------------------
@app.get("/", response_class=FileResponse, tags=["Simulator UI"])
def get_dashboard():
    """Serves the interactive Dark-Mode Teesta Corridor Simulation Dashboard."""
    if not INDEX_HTML.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation dashboard HTML not found at {INDEX_HTML}",
        )
    headers = {
        "Cache-Control": "no-cache, no-store, must-revalidate",
        "Pragma": "no-cache",
        "Expires": "0",
    }
    return FileResponse(INDEX_HTML, media_type="text/html", headers=headers)


@app.get("/simulator", response_class=FileResponse, tags=["Simulator UI"])
def get_simulator():
    """Alias route to serve the interactive simulation dashboard."""
    return get_dashboard()


@app.get("/simulation/grid", tags=["Simulation Engine"])
def get_simulation_grid():
    """
    Returns the web-optimized 504x720 downsampled simulation grid,
    including elevation, slope, height above valley floor, bounding box,
    and Teesta corridor landmarks.
    """
    global _cached_sim_grid
    if _cached_sim_grid is None:
        try:
            _cached_sim_grid = generate_or_load_sim_grid()
        except Exception as err:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate or load simulation grid: {str(err)}",
            )
    return _cached_sim_grid


# -----------------------------------------------------------------------------
# Core Terrain Query Endpoints (Preserved for Downstream Systems)
# -----------------------------------------------------------------------------
@app.get("/health", tags=["Monitoring"])
def health():
    """
    Returns system status, raster grid geometry (5040x7200), CRS (EPSG:4326),
    and bounding box from the verified metadata record.
    """
    try:
        svc = get_terrain_service()
        return svc.get_service_status()
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error accessing BHOOMI terrain deliverables: {str(err)}",
        )


@app.get("/terrain/point", tags=["Terrain Query"])
def get_terrain_point(
    lat: float = Query(
        ...,
        description=f"Latitude in decimal degrees ({TEESTA_BBOX['south_lat']} to {TEESTA_BBOX['north_lat']})",
    ),
    lon: float = Query(
        ...,
        description=f"Longitude in decimal degrees ({TEESTA_BBOX['west_lon']} to {TEESTA_BBOX['east_lon']})",
    ),
    name: Optional[str] = Query(None, description="Optional name/label for the coordinate"),
    window_radius: int = Query(8, description="Pixel radius for local relief context (radius 8 = ~500m window)", ge=1, le=32),
):
    """
    Samples bare-earth elevation (metres), metric slope (degrees), local relief context,
    and topographic indicators for an exact coordinate inside the Teesta study corridor
    at full 30m resolution.
    """
    svc = get_terrain_service()
    try:
        result = svc.query_point(lat=lat, lon=lon, name=name, local_window_radius=window_radius)
        return result
    except OutOfBoundsCoordinateError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "CoordinateOutOfBounds",
                "message": str(err),
                "corridor_bounds_wgs84": TEESTA_BBOX,
            },
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal sampling error: {str(err)}",
        )


@app.post("/terrain/batch", tags=["Terrain Query"])
def post_terrain_batch(request: BatchQueryRequest):
    """
    Evaluates multiple coordinates simultaneously.
    Returns individual point metrics plus comparative relief analysis
    (identifying the lowest point, highest point, and relative elevation deltas).
    """
    if not request.points:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request body must contain at least one coordinate point.",
        )

    svc = get_terrain_service()
    points_dict = [p.model_dump() for p in request.points]
    result = svc.query_batch(points_dict)
    return result


@app.get("/terrain/metadata", tags=["Metadata"])
def get_metadata():
    """Returns the complete JSON metadata record for BHOOMI deliverables."""
    svc = get_terrain_service()
    if not svc.metadata:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terrain metadata record not found in outputs/metadata/terrain_metadata.json",
        )
    return svc.metadata


@app.get("/terrain/isolation-ranking", tags=["Terrain Analysis"])
def get_isolation_ranking():
    """
    Returns the deterministic Regional Terrain Isolation Sequence Table
    for 5 distinct Teesta Corridor zones evaluated directly against
    the 30m bare-earth DEM and metric slope rasters.
    """
    import json
    if ISOLATION_JSON.exists():
        try:
            with open(ISOLATION_JSON, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as err:
            logger.warning(f"Error reading {ISOLATION_JSON}: {err}. Regenerating...")

    try:
        from src.terrain_analysis.regional_isolation_ranking import generate_isolation_ranking
        return generate_isolation_ranking()
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate regional isolation ranking: {str(err)}",
        )


@app.get("/terrain/local-isolation", tags=["Terrain Analysis"])
def get_local_isolation(
    lat: float = Query(
        ...,
        description=f"Latitude in decimal degrees ({TEESTA_BBOX['south_lat']} to {TEESTA_BBOX['north_lat']})",
    ),
    lon: float = Query(
        ...,
        description=f"Longitude in decimal degrees ({TEESTA_BBOX['west_lon']} to {TEESTA_BBOX['east_lon']})",
    ),
    radius_km: float = Query(
        5.0,
        description="Local radius in kilometers (1.0 to 20.0)",
        ge=1.0,
        le=20.0,
    ),
    name: Optional[str] = Query(None, description="Optional name/label for the location"),
):
    """
    Computes real-time dynamic 9-sector local isolation susceptibility rankings
    in a 10km x 10km window around any selected settlement or coordinate.
    Evaluates 30m bare-earth elevation, valley thalweg baseline, and metric slope.
    """
    try:
        svc = get_terrain_service()
        return svc.compute_local_isolation_sequence(
            lat=lat,
            lon=lon,
            radius_km=radius_km,
            location_name=name,
        )
    except OutOfBoundsCoordinateError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "CoordinateOutOfBounds",
                "message": str(err),
                "corridor_bounds_wgs84": TEESTA_BBOX,
            },
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to compute local isolation sequence: {str(err)}",
        )


@app.get("/terrain/transect", tags=["Terrain Analysis"])
def get_terrain_transect(
    lat1: float = Query(
        ...,
        description=f"Start latitude in decimal degrees ({TEESTA_BBOX['south_lat']} to {TEESTA_BBOX['north_lat']})",
    ),
    lon1: float = Query(
        ...,
        description=f"Start longitude in decimal degrees ({TEESTA_BBOX['west_lon']} to {TEESTA_BBOX['east_lon']})",
    ),
    lat2: float = Query(
        ...,
        description=f"End latitude in decimal degrees ({TEESTA_BBOX['south_lat']} to {TEESTA_BBOX['north_lat']})",
    ),
    lon2: float = Query(
        ...,
        description=f"End longitude in decimal degrees ({TEESTA_BBOX['west_lon']} to {TEESTA_BBOX['east_lon']})",
    ),
    samples: int = Query(
        120,
        description="Number of sample points along the cross-section (10 to 500)",
        ge=10,
        le=500,
    ),
):
    """
    Computes a 2D bare-earth elevation cross-section transect between two coordinates
    across any Teesta valley, gorge, or floodplain.
    Returns cumulative distance profile, bare-earth elevations, metric slopes,
    and summary relief metrics (min/max elevation, relief amplitude, and thalweg datum).
    """
    svc = get_terrain_service()
    try:
        return svc.sample_transect(
            lat1=lat1,
            lon1=lon1,
            lat2=lat2,
            lon2=lon2,
            samples=samples,
        )
    except OutOfBoundsCoordinateError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "CoordinateOutOfBounds",
                "message": str(err),
                "corridor_bounds_wgs84": TEESTA_BBOX,
            },
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate terrain transect: {str(err)}",
        )


@app.get("/terrain/export-geojson", tags=["Downstream Integration"])
def export_terrain_geojson(
    download: bool = Query(
        False,
        description="If true, sets Content-Disposition attachment to trigger file download in browser",
    ),
):
    """
    Exports all 10 Teesta Corridor settlements as a standard RFC-7946 FeatureCollection GeoJSON.
    Contains SRTM 30m bare-earth elevation (m), projected metric slope (°), local relief (m),
    thalweg margin, local isolation rank, and BHOOMI prediction ('isolated_likely' vs 'terrain_safe').
    """
    import json
    svc = get_terrain_service()
    try:
        data = svc.export_settlements_geojson()
        if download:
            content = json.dumps(data, indent=2)
            return Response(
                content=content,
                media_type="application/geo+json",
                headers={
                    "Content-Disposition": 'attachment; filename="bhoomi_teesta_terrain_intel.geojson"',
                },
            )
        return data
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export settlements GeoJSON: {str(err)}",
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=8000, reload=True)
