from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utc_now


class SubscriptionPlan(StrEnum):
    WINE = "WINE"
    COFFEE = "COFFEE"
    DUO = "DUO"


class BillingFrequency(StrEnum):
    MONTHLY = "MONTHLY"
    SEMIANNUAL = "SEMIANNUAL"
    ANNUAL = "ANNUAL"


class SubscriptionStatus(StrEnum):
    ATIVA = "ATIVA"
    PAUSADA = "PAUSADA"
    CANCELADA = "CANCELADA"


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        # Um assinante tem no máximo uma assinatura que não esteja cancelada.
        Index(
            "uq_subscriptions_one_open_per_user",
            "user_id",
            unique=True,
            sqlite_where=text("status != 'CANCELADA'"),
            postgresql_where=text("status != 'CANCELADA'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    plan: Mapped[SubscriptionPlan] = mapped_column(Enum(SubscriptionPlan, native_enum=False, length=10))
    frequency: Mapped[BillingFrequency] = mapped_column(Enum(BillingFrequency, native_enum=False, length=12))
    status: Mapped[SubscriptionStatus] = mapped_column(
        Enum(SubscriptionStatus, native_enum=False, length=10), default=SubscriptionStatus.ATIVA
    )
    next_billing_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SubscriptionStatusChange(Base):
    """Histórico de transições de status de uma assinatura."""

    __tablename__ = "subscription_status_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="CASCADE"), index=True
    )
    from_status: Mapped[SubscriptionStatus | None] = mapped_column(
        Enum(SubscriptionStatus, native_enum=False, length=10), nullable=True
    )
    to_status: Mapped[SubscriptionStatus] = mapped_column(Enum(SubscriptionStatus, native_enum=False, length=10))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
