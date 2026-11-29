from typing import Tuple
from pydantic import BaseModel, ConfigDict


class AOIPresetSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    shortName: str
    description: str
    bounds: Tuple[Tuple[float, float], Tuple[float, float]]
    center: Tuple[float, float]
    zoom: int
