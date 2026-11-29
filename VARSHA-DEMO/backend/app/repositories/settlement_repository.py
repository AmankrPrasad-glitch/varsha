from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.activity import ActivityEventModel
from app.models.settlement import SettlementModel


class SettlementRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self, aoi_id: Optional[str] = None) -> List[SettlementModel]:
        stmt = select(SettlementModel)
        if aoi_id and aoi_id != "teesta_full":
            stmt = stmt.where(SettlementModel.aoi == aoi_id)
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, settlement_id: str) -> Optional[SettlementModel]:
        return self.db.get(SettlementModel, settlement_id)

    def list_activity(self) -> List[ActivityEventModel]:
        return list(self.db.scalars(select(ActivityEventModel)).all())
