from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.product import Product
from app.models.user import utc_now


class BoxStatus(StrEnum):
    CURADA = "CURADA"
    MONTADA = "MONTADA"
    EM_TRANSITO = "EM_TRANSITO"
    ENTREGUE = "ENTREGUE"


# Ordem do tracker de entregas. A caixa só avança para o próximo passo.
BOX_STATUS_ORDER = (BoxStatus.CURADA, BoxStatus.MONTADA, BoxStatus.EM_TRANSITO, BoxStatus.ENTREGUE)


class Box(Base):
    """Caixa mensal de uma assinatura. Uma por edição."""

    __tablename__ = "boxes"
    __table_args__ = (UniqueConstraint("subscription_id", "edition_number", name="uq_boxes_edition"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id", ondelete="CASCADE"), index=True)
    edition_number: Mapped[int] = mapped_column(Integer)
    status: Mapped[BoxStatus] = mapped_column(Enum(BoxStatus, native_enum=False, length=12), default=BoxStatus.CURADA)
    curated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    # Até este instante o assinante pode trocar itens. Depois disso, a caixa está fechada.
    swap_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    items: Mapped[list["BoxItem"]] = relationship(
        back_populates="box", cascade="all, delete-orphan", order_by="BoxItem.id", lazy="selectin"
    )


class BoxItem(Base):
    __tablename__ = "box_items"
    __table_args__ = (UniqueConstraint("box_id", "product_id", name="uq_box_items_product"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    box_id: Mapped[int] = mapped_column(ForeignKey("boxes.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))

    box: Mapped[Box] = relationship(back_populates="items")
    product: Mapped[Product] = relationship(lazy="joined")


class BoxChange(Base):
    """Histórico de trocas de itens feitas pelo assinante."""

    __tablename__ = "box_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    box_id: Mapped[int] = mapped_column(ForeignKey("boxes.id", ondelete="CASCADE"), index=True)
    removed_product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    added_product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="RESTRICT"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class BoxStatusChange(Base):
    __tablename__ = "box_status_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    box_id: Mapped[int] = mapped_column(ForeignKey("boxes.id", ondelete="CASCADE"), index=True)
    from_status: Mapped[BoxStatus | None] = mapped_column(Enum(BoxStatus, native_enum=False, length=12), nullable=True)
    to_status: Mapped[BoxStatus] = mapped_column(Enum(BoxStatus, native_enum=False, length=12))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
