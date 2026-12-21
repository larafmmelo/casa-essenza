from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.clock import now_utc
from app.core.database import get_db
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.user import User, UserRole
from app.schemas.admin_panel import ChurnRiskPublic, OverviewPublic, ProductRatingPublic, SubscriptionAdminPublic
from app.services import churn_service, metrics_service

router = APIRouter(prefix="/admin", tags=["admin-panel"])
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/metrics", response_model=OverviewPublic)
def read_overview(_admin: AdminUser, db: DbSession) -> dict:
    return metrics_service.overview(db)


@router.get("/metrics/product-ratings", response_model=list[ProductRatingPublic])
def read_product_ratings(
    _admin: AdminUser,
    db: DbSession,
    min_entries: Annotated[int, Query(ge=1, le=1000)] = 1,
) -> list[dict]:
    return metrics_service.product_ratings(db, min_entries=min_entries)


@router.get("/churn-risk", response_model=list[ChurnRiskPublic])
def read_churn_risk(_admin: AdminUser, db: DbSession) -> list:
    return [
        {"subscription_id": r.subscription_id, "user_id": r.user_id, "points": r.points,
         "level": r.level, "signals": r.signals}
        for r in churn_service.churn_risks(db, now_utc())
    ]


@router.get("/subscriptions", response_model=list[SubscriptionAdminPublic])
def list_subscriptions(
    _admin: AdminUser,
    db: DbSession,
    status: Annotated[SubscriptionStatus | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[dict]:
    statement = select(Subscription).order_by(Subscription.id).limit(limit).offset(offset)
    if status is not None:
        statement = statement.where(Subscription.status == status)
    return [
        {"id": s.id, "user_id": s.user_id, "plan": s.plan, "frequency": s.frequency, "status": s.status,
         "next_billing_date": s.next_billing_date.isoformat(), "created_at": s.created_at}
        for s in db.scalars(statement)
    ]
