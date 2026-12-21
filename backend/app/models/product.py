from enum import StrEnum

from sqlalchemy import JSON, Boolean, CheckConstraint, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.producer import Producer
from app.models.region import Region


class ProductType(StrEnum):
    WINE = "WINE"
    COFFEE = "COFFEE"


SENSORY_COLUMNS = ("acidity", "body", "sweetness", "intensity", "complexity")


def _score_constraint(column: str) -> CheckConstraint:
    # Garante no banco a faixa 0-100, mesmo que uma regra de validação seja contornada.
    return CheckConstraint(f"{column} BETWEEN 0 AND 100", name=f"ck_products_{column}_range")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("ix_products_type_active", "product_type", "is_active"),
        *(_score_constraint(column) for column in SENSORY_COLUMNS),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_type: Mapped[ProductType] = mapped_column(Enum(ProductType, native_enum=False, length=10))
    name: Mapped[str] = mapped_column(String(160))
    producer_id: Mapped[int] = mapped_column(ForeignKey("producers.id", ondelete="RESTRICT"))
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="RESTRICT"))
    origin_country: Mapped[str] = mapped_column(String(80))
    lot_or_vintage: Mapped[str] = mapped_column(String(40))
    tasting_notes: Mapped[list[str]] = mapped_column(JSON, default=list)
    preparation: Mapped[str] = mapped_column(String(200))
    harmonization_suggestion: Mapped[str] = mapped_column(String(200), default="", server_default="")

    # Escala 0-100 para cada dimensão. Em vinhos, "intensity" é o tanino; em cafés, a torra.
    acidity: Mapped[int] = mapped_column(Integer)
    body: Mapped[int] = mapped_column(Integer)
    sweetness: Mapped[int] = mapped_column(Integer)
    intensity: Mapped[int] = mapped_column(Integer)
    complexity: Mapped[int] = mapped_column(Integer)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    producer: Mapped[Producer] = relationship(lazy="joined")
    region: Mapped[Region] = relationship(lazy="joined")
