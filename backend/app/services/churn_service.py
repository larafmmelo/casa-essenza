"""Risco de cancelamento por regra transparente.

ISTO NÃO É UM MODELO DE MACHINE LEARNING. É uma soma de pontos com sinais conhecidos, documentada em
docs/regras-de-churn.md. Cada ponto tem uma causa que pode ser mostrada ao administrador.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.clock import as_utc
from app.models.subscription import Subscription, SubscriptionStatus, SubscriptionStatusChange
from app.models.tasting import TastingEntry

PAUSE_THRESHOLD = timedelta(days=30)
NEGATIVE_RATING_MAX = 2
NEGATIVE_WINDOW = timedelta(days=90)
MEDIUM_FROM = 2
HIGH_FROM = 4


@dataclass(frozen=True)
class ChurnRisk:
    subscription_id: int
    user_id: int
    points: int
    level: str
    signals: list[str]


def level_for(points: int) -> str:
    if points >= HIGH_FROM:
        return "ALTO"
    if points >= MEDIUM_FROM:
        return "MEDIO"
    return "BAIXO"


def churn_risks(db: Session, now: datetime) -> list[ChurnRisk]:
    """Assinaturas ativas ou pausadas com pelo menos um ponto, da maior para a menor pontuação."""
    subscriptions = db.scalars(
        select(Subscription).where(Subscription.status.in_([SubscriptionStatus.ATIVA, SubscriptionStatus.PAUSADA]))
    ).all()

    risks: list[ChurnRisk] = []
    for subscription in subscriptions:
        points = 0
        signals: list[str] = []

        if subscription.status == SubscriptionStatus.PAUSADA:
            paused_since = _paused_since(db, subscription.id)
            if paused_since is not None and now - as_utc(paused_since) >= PAUSE_THRESHOLD:
                points += 2
                signals.append("Pausada há 30 dias ou mais (2 pontos).")

        negatives = _recent_negative_ratings(db, subscription.user_id, now)
        if negatives >= 2:
            points += 2
            signals.append(f"{negatives} avaliações negativas nos últimos 90 dias (2 pontos).")
        elif negatives == 1:
            points += 1
            signals.append("1 avaliação negativa nos últimos 90 dias (1 ponto).")

        if points > 0:
            risks.append(ChurnRisk(subscription.id, subscription.user_id, points, level_for(points), signals))

    return sorted(risks, key=lambda risk: (-risk.points, risk.subscription_id))


def _paused_since(db: Session, subscription_id: int) -> datetime | None:
    statement = (
        select(SubscriptionStatusChange.changed_at)
        .where(
            SubscriptionStatusChange.subscription_id == subscription_id,
            SubscriptionStatusChange.to_status == SubscriptionStatus.PAUSADA,
        )
        .order_by(SubscriptionStatusChange.changed_at.desc())
        .limit(1)
    )
    return db.scalar(statement)


def _recent_negative_ratings(db: Session, user_id: int, now: datetime) -> int:
    since = now - NEGATIVE_WINDOW
    statement = (
        select(func.count())
        .select_from(TastingEntry)
        .where(
            TastingEntry.user_id == user_id,
            TastingEntry.rating <= NEGATIVE_RATING_MAX,
            TastingEntry.created_at >= since.replace(tzinfo=None),
        )
    )
    return db.scalar(statement) or 0
