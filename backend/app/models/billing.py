from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, Enum, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utc_now


class ChargeStatus(StrEnum):
    APROVADO = "APROVADO"
    FALHA = "FALHA"
    RETRY = "RETRY"


class ChargeAttempt(Base):
    """Uma tentativa de cobrança simulada. Não há integração com pagamento real."""

    __tablename__ = "charge_attempts"
    __table_args__ = (
        CheckConstraint("amount_cents >= 0", name="ck_charge_attempts_amount_non_negative"),
        # Bloqueia cobrança duplicada: só pode haver uma aprovada por assinatura e por período.
        Index(
            "uq_charge_attempts_one_approved_per_period",
            "subscription_id",
            "billing_date",
            unique=True,
            sqlite_where=text("status = 'APROVADO'"),
            postgresql_where=text("status = 'APROVADO'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    subscription_id: Mapped[int] = mapped_column(ForeignKey("subscriptions.id", ondelete="CASCADE"), index=True)
    billing_date: Mapped[date] = mapped_column(Date)
    attempt_number: Mapped[int] = mapped_column(Integer)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True)
    amount_cents: Mapped[int] = mapped_column(Integer)
    # Resultado pedido na criação. Serve para a idempotência: o status muda depois (RETRY vira FALHA).
    requested_outcome: Mapped[ChargeStatus] = mapped_column(Enum(ChargeStatus, native_enum=False, length=10))
    status: Mapped[ChargeStatus] = mapped_column(Enum(ChargeStatus, native_enum=False, length=10))
    failure_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class WebhookEvent(Base):
    """Registro de eventos recebidos do provedor simulado. event_id é único: evita processar duas vezes."""

    __tablename__ = "webhook_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(80), unique=True)
    event_type: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict] = mapped_column(JSON)
    processed: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
