from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.settlement import SettlementSchema
from app.services.aoi_service import AOIService
from app.services.settlement_service import SettlementService

router = APIRouter(prefix="/settlements", tags=["Settlements"])


@router.get("", response_model=List[SettlementSchema])
def list_settlements(
    aoi: Optional[str] = Query(None, min_length=2, max_length=64, pattern="^[a-z0-9_]+$"),
    db: Session = Depends(get_db),
) -> List[SettlementSchema]:
    if aoi is not None and AOIService(db).get_aoi(aoi) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"AOI '{aoi}' not found",
        )
    return SettlementService(db).list_settlements(aoi_id=aoi)


@router.get("/{settlement_id}", response_model=SettlementSchema)
def get_settlement(
    settlement_id: str = Path(..., min_length=2, max_length=64, pattern="^[a-z0-9_]+$"),
    db: Session = Depends(get_db),
) -> SettlementSchema:
    item = SettlementService(db).get_settlement(settlement_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Settlement '{settlement_id}' not found",
        )
    return item
