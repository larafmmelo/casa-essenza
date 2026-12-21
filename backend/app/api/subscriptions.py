from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.clock import today_utc
from app.core.database import get_db
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.user import User
from app.schemas.subscription import StatusChangePublic, SubscriptionCreate, SubscriptionPublic
from app.services import subscription_service
from app.services.pdf_service import build_subscription_summary_pdf
from app.services.pricing import build_quote

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])
CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=SubscriptionPublic, status_code=status.HTTP_201_CREATED)
def create_subscription(data: SubscriptionCreate, user: CurrentUser, db: DbSession) -> Subscription:
    return subscription_service.create_subscription(db, user, data.plan, data.frequency, today_utc())


@router.get("", response_model=list[SubscriptionPublic])
def list_my_subscriptions(user: CurrentUser, db: DbSession) -> list[Subscription]:
    return subscription_service.list_subscriptions_for_user(db, user.id)


@router.get("/{subscription_id}", response_model=SubscriptionPublic)
def read_subscription(subscription_id: int, user: CurrentUser, db: DbSession) -> Subscription:
    return subscription_service.get_subscription_for_viewer(db, subscription_id, user)


@router.post("/{subscription_id}/pause", response_model=SubscriptionPublic)
def pause_subscription(subscription_id: int, user: CurrentUser, db: DbSession) -> Subscription:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, user)
    return subscription_service.change_status(db, subscription, SubscriptionStatus.PAUSADA)


@router.post("/{subscription_id}/resume", response_model=SubscriptionPublic)
def resume_subscription(subscription_id: int, user: CurrentUser, db: DbSession) -> Subscription:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, user)
    return subscription_service.change_status(db, subscription, SubscriptionStatus.ATIVA)


@router.post("/{subscription_id}/cancel", response_model=SubscriptionPublic)
def cancel_subscription(subscription_id: int, user: CurrentUser, db: DbSession) -> Subscription:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, user)
    return subscription_service.change_status(db, subscription, SubscriptionStatus.CANCELADA)


@router.get("/{subscription_id}/status-history", response_model=list[StatusChangePublic])
def read_status_history(subscription_id: int, user: CurrentUser, db: DbSession):
    subscription_service.get_subscription_for_viewer(db, subscription_id, user)
    return subscription_service.list_status_changes(db, subscription_id)


@router.get("/{subscription_id}/summary.pdf")
def read_summary_pdf(subscription_id: int, user: CurrentUser, db: DbSession) -> Response:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, user)
    subscriber = db.get(User, subscription.user_id)
    quote = build_quote(subscription.plan, subscription.frequency, subscription.next_billing_date)
    pdf = build_subscription_summary_pdf(subscription, subscriber.full_name, quote)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="assinatura-{subscription.id}.pdf"'},
    )
