from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.product import Product
from app.models.user import utc_now


class TastingEntry(Base):
    """Registro do diário de degustação (Archive Log)."""

    __tablename__ = "tasting_entries"
    __table_args__ = (CheckConstraint("rating BETWEEN 1 AND 5", name="ck_tasting_entries_rating_range"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    rating: Mapped[int] = mapped_column(Integer)
    sensory_notes: Mapped[str] = mapped_column(Text, default="")
    occasion: Mapped[str] = mapped_column(String(80), default="")
    companion: Mapped[str] = mapped_column(String(80), default="")
    photo_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    product: Mapped[Product] = relationship(lazy="joined")
