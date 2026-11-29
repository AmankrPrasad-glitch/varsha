from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.activity import ActivityEventSchema
from app.services.settlement_service import SettlementService

router = APIRouter(prefix="/activity", tags=["Activity"])


@router.get("", response_model=List[ActivityEventSchema])
def list_activity(db: Session = Depends(get_db)) -> List[ActivityEventSchema]:
    return SettlementService(db).list_activity()
