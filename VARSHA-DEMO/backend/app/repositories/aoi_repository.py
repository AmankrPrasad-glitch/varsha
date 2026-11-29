from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.aoi import AOIPresetModel


class AOIRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> List[AOIPresetModel]:
        return list(self.db.scalars(select(AOIPresetModel)).all())

    def get_by_id(self, aoi_id: str) -> Optional[AOIPresetModel]:
        return self.db.get(AOIPresetModel, aoi_id)
