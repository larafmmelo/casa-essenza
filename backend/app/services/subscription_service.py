from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.subscription import (
    BillingFrequency,
    Subscription,
    SubscriptionPlan,
    SubscriptionStatus,
    SubscriptionStatusChange,
)
from app.models.user import User, UserRole

# Transições permitidas. CANCELADA é um estado final: uma assinatura cancelada não volta.
ALLOWED_TRANSITIONS: dict[SubscriptionStatus, frozenset[SubscriptionStatus]] = {
    SubscriptionStatus.ATIVA: frozenset({SubscriptionStatus.PAUSADA, SubscriptionStatus.CANCELADA}),
    SubscriptionStatus.PAUSADA: frozenset({SubscriptionStatus.ATIVA, SubscriptionStatus.CANCELADA}),
    SubscriptionStatus.CANCELADA: frozenset(),
}


def create_subscription(
    db: Session,
    user: User,
    plan: SubscriptionPlan,
    frequency: BillingFrequency,
    today: date,
) -> Subscription:
    if has_open_subscription(db, user.id):
        raise ConflictError("Você já tem uma assinatura ativa ou pausada.")

    subscription = Subscription(
        user_id=user.id,
        plan=plan,
        frequency=frequency,
        status=SubscriptionStatus.ATIVA,
        next_billing_date=today,
    )
    db.add(subscription)
    try:
        db.flush()
    except IntegrityError as error:
        # Duas requisições simultâneas podem passar pela checagem; o índice parcial é a barreira final.
        db.rollback()
        raise ConflictError("Você já tem uma assinatura ativa ou pausada.") from error

    db.add(SubscriptionStatusChange(subscription_id=subscription.id, from_status=None, to_status=subscription.status))
    db.commit()
    db.refresh(subscription)
    return subscription


def has_open_subscription(db: Session, user_id: int) -> bool:
    statement = select(Subscription.id).where(
        Subscription.user_id == user_id,
        Subscription.status != SubscriptionStatus.CANCELADA,
    )
    return db.scalar(statement) is not None


def change_status(db: Session, subscription: Subscription, target: SubscriptionStatus) -> Subscription:
    if target not in ALLOWED_TRANSITIONS[subscription.status]:
        raise ConflictError(f"Não é possível mudar a assinatura de {subscription.status} para {target}.")

    db.add(
        SubscriptionStatusChange(
            subscription_id=subscription.id,
            from_status=subscription.status,
            to_status=target,
        )
    )
    subscription.status = target
    db.commit()
    db.refresh(subscription)
    return subscription


def list_subscriptions_for_user(db: Session, user_id: int) -> list[Subscription]:
    statement = select(Subscription).where(Subscription.user_id == user_id).order_by(Subscription.id)
    return list(db.scalars(statement))


def get_subscription_for_viewer(db: Session, subscription_id: int, viewer: User) -> Subscription:
    """Dono da assinatura ou administrador. Para os demais, responde 404 para não revelar que ela existe."""
    subscription = db.get(Subscription, subscription_id)
    if subscription is None or (viewer.role != UserRole.ADMIN and subscription.user_id != viewer.id):
        raise NotFoundError("Assinatura não encontrada.")
    return subscription


def list_status_changes(db: Session, subscription_id: int) -> list[SubscriptionStatusChange]:
    statement = (
        select(SubscriptionStatusChange)
        .where(SubscriptionStatusChange.subscription_id == subscription_id)
        .order_by(SubscriptionStatusChange.id)
    )
    return list(db.scalars(statement))
