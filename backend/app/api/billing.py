from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import IdempotencyKey, get_current_user, require_role
from app.core.database import get_db
from app.models.billing import ChargeAttempt
from app.models.user import User, UserRole
from app.schemas.subscription import ChargeAttemptPublic, ChargeCreate
from app.services import billing_service, subscription_service

router = APIRouter(prefix="/subscriptions", tags=["billing"])
CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/{subscription_id}/charges", response_model=list[ChargeAttemptPublic])
def list_charges(subscription_id: int, user: CurrentUser, db: DbSession) -> list[ChargeAttempt]:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, user)
    return billing_service.list_charges(db, subscription.id)


@router.post(
    "/{subscription_id}/charges",
    response_model=ChargeAttemptPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_charge(
    subscription_id: int,
    data: ChargeCreate,
    _admin: AdminUser,
    db: DbSession,
    idempotency_key: IdempotencyKey,
) -> ChargeAttempt:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, _admin)
    return billing_service.create_charge(db, subscription, data.outcome, idempotency_key)


@router.post(
    "/{subscription_id}/charges/retry",
    response_model=ChargeAttemptPublic,
    status_code=status.HTTP_201_CREATED,
)
def retry_charge(
    subscription_id: int,
    data: ChargeCreate,
    _admin: AdminUser,
    db: DbSession,
    idempotency_key: IdempotencyKey,
) -> ChargeAttempt:
    subscription = subscription_service.get_subscription_for_viewer(db, subscription_id, _admin)
    return billing_service.retry_charge(db, subscription, data.outcome, idempotency_key)
