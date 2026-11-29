from typing import Optional
from pydantic import BaseModel, ConfigDict


class ActivityEventSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    timestamp: str
    module: str
    severity: str
    message: str
    settlementId: Optional[str] = None
