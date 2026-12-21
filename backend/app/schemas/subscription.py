from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.models.billing import ChargeStatus
from app.models.subscription import BillingFrequency, SubscriptionPlan, SubscriptionStatus


class SubscriptionCreate(BaseModel):
    plan: SubscriptionPlan
    frequency: BillingFrequency


class SubscriptionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    plan: SubscriptionPlan
    frequency: BillingFrequency
    status: SubscriptionStatus
    next_billing_date: date
    created_at: datetime


class StatusChangePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: SubscriptionStatus | None
    to_status: SubscriptionStatus
    changed_at: datetime


class QuotePublic(BaseModel):
    plan: SubscriptionPlan
    frequency: BillingFrequency
    products_cents: int
    discount_cents: int
    shipping_cents: int
    box_total_cents: int
    boxes_per_cycle: int
    cycle_total_cents: int
    next_billing_date: date


class ChargeCreate(BaseModel):
    # Resultado simulado da cobrança. Não há dados de cartão nem integração com pagamento real.
    outcome: Literal["APROVADO", "FALHA", "RETRY"]


class ChargeAttemptPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subscription_id: int
    billing_date: date
    attempt_number: int
    amount_cents: int
    status: ChargeStatus
    failure_reason: str | None
    created_at: datetime


class WebhookPaymentEvent(BaseModel):
    event_id: str
    type: Literal["charge.updated"]
    idempotency_key: str
    status: Literal["APROVADO", "FALHA"]
