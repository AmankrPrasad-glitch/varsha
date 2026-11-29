from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.base import Base


class AOIPresetModel(Base):
    __tablename__ = "aoi_presets"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    short_name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    south_lat: Mapped[float] = mapped_column(Float, nullable=False)
    west_lon: Mapped[float] = mapped_column(Float, nullable=False)
    north_lat: Mapped[float] = mapped_column(Float, nullable=False)
    east_lon: Mapped[float] = mapped_column(Float, nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lon: Mapped[float] = mapped_column(Float, nullable=False)
    zoom: Mapped[int] = mapped_column(Integer, nullable=False)
