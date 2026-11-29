from typing import List
from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.aoi import AOIPresetSchema
from app.services.aoi_service import AOIService

router = APIRouter(prefix="/aois", tags=["AOIs"])


@router.get("", response_model=List[AOIPresetSchema])
def list_aois(db: Session = Depends(get_db)) -> List[AOIPresetSchema]:
    return AOIService(db).list_aois()


@router.get("/{aoi_id}", response_model=AOIPresetSchema)
def get_aoi(
    aoi_id: str = Path(..., min_length=2, max_length=64, pattern="^[a-z0-9_]+$"),
    db: Session = Depends(get_db),
) -> AOIPresetSchema:
    aoi = AOIService(db).get_aoi(aoi_id)
    if aoi is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"AOI '{aoi_id}' not found",
        )
    return aoi
