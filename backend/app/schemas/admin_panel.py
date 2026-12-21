from datetime import datetime

from pydantic import BaseModel, Field


class OverviewPublic(BaseModel):
    active_subscribers: int
    paused_subscriptions: int
    swap_rate_percent: int
    boxes_curated: int
    swaps: int


class ProductRatingPublic(BaseModel):
    product_id: int
    name: str
    average_rating: float
    entries: int


class ChurnRiskPublic(BaseModel):
    subscription_id: int
    user_id: int
    points: int
    level: str
    signals: list[str] = Field(default_factory=list)


class SubscriptionAdminPublic(BaseModel):
    id: int
    user_id: int
    plan: str
    frequency: str
    status: str
    next_billing_date: str
    created_at: datetime
