from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.logging import logger
from app.database.session import get_db
from app.models.aoi import AOIPresetModel
from app.models.settlement import SettlementModel
from app.schemas.health import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def get_health(db: Session = Depends(get_db)) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        aoi_count = db.scalar(select(func.count()).select_from(AOIPresetModel)) or 0
        settlement_count = db.scalar(select(func.count()).select_from(SettlementModel)) or 0
        return HealthResponse(
            status="healthy",
            service=settings.APP_NAME,
            version=settings.APP_VERSION,
            environment=settings.ENVIRONMENT,
            database="connected",
            aoi_count=int(aoi_count),
            settlement_count=int(settlement_count),
        )
    except Exception as exc:
        logger.error("Health check database failure: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
