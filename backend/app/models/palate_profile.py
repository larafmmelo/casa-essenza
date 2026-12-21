from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utc_now


class PalateProfile(Base):
    """Preferências sensoriais de um assinante. Um perfil por usuário."""

    __tablename__ = "palate_profiles"
    __table_args__ = tuple(
        CheckConstraint(f"{column} BETWEEN 0 AND 100", name=f"ck_palate_profiles_{column}_range")
        for column in ("acidity", "body", "sweetness", "intensity", "complexity")
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    acidity: Mapped[int] = mapped_column(Integer)
    body: Mapped[int] = mapped_column(Integer)
    sweetness: Mapped[int] = mapped_column(Integer)
    intensity: Mapped[int] = mapped_column(Integer)
    complexity: Mapped[int] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
