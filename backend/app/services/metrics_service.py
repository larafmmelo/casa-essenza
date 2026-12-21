"""Métricas do painel administrativo. Cada indicador tem fórmula explícita (ver docs/regras-de-churn.md)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.box import Box, BoxChange, BoxItem
from app.models.product import Product
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.tasting import TastingEntry


def overview(db: Session) -> dict:
    active = _count(db, select(func.count()).select_from(Subscription).where(
        Subscription.status == SubscriptionStatus.ATIVA))
    paused = _count(db, select(func.count()).select_from(Subscription).where(
        Subscription.status == SubscriptionStatus.PAUSADA))
    swaps = _count(db, select(func.count()).select_from(BoxChange))
    items = _count(db, select(func.count()).select_from(BoxItem))
    boxes = _count(db, select(func.count()).select_from(Box))
    return {
        "active_subscribers": active,
        "paused_subscriptions": paused,
        # Trocas feitas divididas pelos itens montados. Sem itens, a taxa é zero.
        "swap_rate_percent": round(100 * swaps / items) if items else 0,
        "boxes_curated": boxes,
        "swaps": swaps,
    }


def product_ratings(db: Session, min_entries: int = 1) -> list[dict]:
    """Média de avaliações por produto (lote), da maior para a menor média. Empate: mais avaliações primeiro."""
    average = func.avg(TastingEntry.rating).label("average")
    count = func.count(TastingEntry.id).label("entries")
    statement = (
        select(Product.id, Product.name, average, count)
        .join(TastingEntry, TastingEntry.product_id == Product.id)
        .group_by(Product.id, Product.name)
        .having(count >= min_entries)
        .order_by(average.desc(), count.desc(), Product.name)
    )
    return [
        {"product_id": row.id, "name": row.name, "average_rating": round(float(row.average), 2), "entries": row.entries}
        for row in db.execute(statement)
    ]


def _count(db: Session, statement) -> int:
    return db.scalar(statement) or 0
