from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.aoi import AOIPresetModel
from app.repositories.aoi_repository import AOIRepository
from app.schemas.aoi import AOIPresetSchema


def _to_aoi_schema(row: AOIPresetModel) -> AOIPresetSchema:
    return AOIPresetSchema(
        id=row.id,
        name=row.name,
        shortName=row.short_name,
        description=row.description,
        bounds=((row.south_lat, row.west_lon), (row.north_lat, row.east_lon)),
        center=(row.center_lat, row.center_lon),
        zoom=row.zoom,
    )


class AOIService:
    def __init__(self, db: Session):
        self.repo = AOIRepository(db)

    def list_aois(self) -> List[AOIPresetSchema]:
        return [_to_aoi_schema(r) for r in self.repo.list_all()]

    def get_aoi(self, aoi_id: str) -> Optional[AOIPresetSchema]:
        row = self.repo.get_by_id(aoi_id)
        return _to_aoi_schema(row) if row else None
