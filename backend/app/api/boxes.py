from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_role
from app.core.clock import now_utc
from app.core.database import get_db
from app.models.box import Box
from app.models.subscription import Subscription
from app.models.user import User, UserRole
from app.schemas.box import BoxPublic, BoxStatusChangePublic, BoxStatusInput, SwapInput
from app.services import box_service, subscription_service

router = APIRouter(tags=["boxes"])
CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
DbSession = Annotated[Session, Depends(get_db)]


def _public(box: Box) -> BoxPublic:
    # O instante vem do relógio do servidor, nunca do cliente.
    public = BoxPublic.model_validate(box)
    return public.model_copy(update={"swap_open": box_service.is_swap_open(box, now_utc())})


@router.post("/subscriptions/{subscription_id}/boxes", response_model=BoxPublic, status_code=status.HTTP_201_CREATED)
def curate_box(subscription_id: int, admin: AdminUser, db: DbSession) -> BoxPublic:
    subscription = _subscription(db, subscription_id, admin)
    return _public(box_service.curate_box(db, subscription, now_utc()))


@router.get("/subscriptions/{subscription_id}/boxes", response_model=list[BoxPublic])
def list_boxes(subscription_id: int, user: CurrentUser, db: DbSession) -> list[BoxPublic]:
    _subscription(db, subscription_id, user)
    return [_public(box) for box in box_service.list_boxes(db, subscription_id)]


@router.get("/boxes/{box_id}", response_model=BoxPublic)
def read_box(box_id: int, user: CurrentUser, db: DbSession) -> BoxPublic:
    return _public(box_service.get_box_for_viewer(db, box_id, user))


@router.post("/boxes/{box_id}/items/{item_id}/swap", response_model=BoxPublic)
def swap_item(box_id: int, item_id: int, data: SwapInput, user: CurrentUser, db: DbSession) -> BoxPublic:
    box = box_service.get_box_for_viewer(db, box_id, user)
    subscription = db.get(Subscription, box.subscription_id)
    updated = box_service.swap_item(db, box, subscription, user, item_id, data.substitute_product_id, now_utc())
    return _public(updated)


@router.post("/boxes/{box_id}/status", response_model=BoxPublic)
def advance_status(box_id: int, data: BoxStatusInput, admin: AdminUser, db: DbSession) -> BoxPublic:
    box = box_service.get_box_for_viewer(db, box_id, admin)
    return _public(box_service.advance_status(db, box, data.status, now_utc()))


@router.get("/boxes/{box_id}/status-history", response_model=list[BoxStatusChangePublic])
def read_status_history(box_id: int, user: CurrentUser, db: DbSession):
    box_service.get_box_for_viewer(db, box_id, user)
    return box_service.list_status_changes(db, box_id)


def _subscription(db: Session, subscription_id: int, viewer: User) -> Subscription:
    # Mesma regra de acesso das assinaturas: dono ou administrador; os demais recebem 404.
    return subscription_service.get_subscription_for_viewer(db, subscription_id, viewer)
