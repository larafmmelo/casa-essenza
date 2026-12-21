from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BrewRecipe(Base):
    """Receita de extração de um café. Cada café tem no máximo uma receita."""

    __tablename__ = "brew_recipes"
    __table_args__ = (
        CheckConstraint("coffee_grams > 0", name="ck_brew_recipes_coffee_positive"),
        CheckConstraint("water_ml > 0", name="ck_brew_recipes_water_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), unique=True)
    method: Mapped[str] = mapped_column(String(40))
    coffee_grams: Mapped[int] = mapped_column(Integer)
    water_ml: Mapped[int] = mapped_column(Integer)
    # Lista de etapas: {"name": str, "seconds": int, "water_ml": int}
    steps: Mapped[list[dict]] = mapped_column(JSON)


class PlaylistTrack(Base):
    """Faixa da playlist de harmonização. Sem áudio: só metadados e links autorizados."""

    __tablename__ = "playlist_tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    artist: Mapped[str] = mapped_column(String(120))
    occasion: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    external_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # Faixas de demonstração não têm áudio nem link. Ficam claramente identificadas.
    is_demonstration: Mapped[bool] = mapped_column(Boolean, default=True)
