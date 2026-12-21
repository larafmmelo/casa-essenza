"""Caixa mensal: curadoria automática, troca de itens dentro da janela e tracker de entregas."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.box import BOX_STATUS_ORDER, Box, BoxChange, BoxItem, BoxStatus, BoxStatusChange
from app.models.palate_profile import PalateProfile
from app.models.product import Product, ProductType
from app.models.subscription import Subscription, SubscriptionPlan, SubscriptionStatus
from app.models.user import User
from app.services.palate_service import compute_match_percent, list_matches
from app.services.subscription_service import get_subscription_for_viewer

SWAP_WINDOW = timedelta(hours=48)
# Substituto abaixo desse percentual de compatibilidade não entra na caixa.
MIN_SWAP_MATCH_PERCENT = 60

TYPES_BY_PLAN: dict[SubscriptionPlan, tuple[ProductType, ...]] = {
    SubscriptionPlan.WINE: (ProductType.WINE,),
    SubscriptionPlan.COFFEE: (ProductType.COFFEE,),
    SubscriptionPlan.DUO: (ProductType.WINE, ProductType.COFFEE),
}


def curate_box(db: Session, subscription: Subscription, now: datetime) -> Box:
    if subscription.status != SubscriptionStatus.ATIVA:
        raise ConflictError("Só é possível montar a caixa de assinaturas ativas.")

    profile = db.scalar(select(PalateProfile).where(PalateProfile.user_id == subscription.user_id))
    if profile is None:
        raise ConflictError("O assinante precisa configurar o perfil de paladar antes da curadoria.")

    picks: list[Product] = []
    for product_type in TYPES_BY_PLAN[subscription.plan]:
        ranked = list_matches(db, profile, product_type)
        if not ranked:
            raise ConflictError(f"Não há produtos ativos do tipo {product_type} para montar a caixa.")
        # Melhor compatibilidade primeiro; list_matches já desempata por nome.
        picks.append(ranked[0][0])

    edition = _count_boxes(db, subscription.id) + 1
    box = Box(
        subscription_id=subscription.id,
        edition_number=edition,
        status=BoxStatus.CURADA,
        curated_at=now,
        swap_deadline=now + SWAP_WINDOW,
    )
    box.items = [BoxItem(product=product) for product in picks]
    db.add(box)
    db.flush()
    db.add(BoxStatusChange(box_id=box.id, from_status=None, to_status=BoxStatus.CURADA, changed_at=now))
    db.commit()
    db.refresh(box)
    return box


def list_boxes(db: Session, subscription_id: int) -> list[Box]:
    statement = select(Box).where(Box.subscription_id == subscription_id).order_by(Box.edition_number)
    return list(db.scalars(statement))


def get_box_for_viewer(db: Session, box_id: int, viewer: User) -> Box:
    box = db.get(Box, box_id)
    if box is None:
        raise NotFoundError("Caixa não encontrada.")
    # Reutiliza a regra de acesso da assinatura: dono ou administrador; os demais recebem 404.
    get_subscription_for_viewer(db, box.subscription_id, viewer)
    return box


def _as_utc(moment: datetime) -> datetime:
    # SQLite devolve datetimes sem fuso. Os valores gravados são sempre UTC, então tratamos como UTC.
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


def is_swap_open(box: Box, now: datetime) -> bool:
    return box.status == BoxStatus.CURADA and now <= _as_utc(box.swap_deadline)


def swap_item(
    db: Session,
    box: Box,
    subscription: Subscription,
    viewer: User,
    item_id: int,
    substitute_id: int,
    now: datetime,
) -> Box:
    # A troca é só do assinante dono. Administradores consultam, mas não trocam em nome do cliente.
    if subscription.user_id != viewer.id:
        raise NotFoundError("Caixa não encontrada.")
    if box.status != BoxStatus.CURADA:
        raise ConflictError("A caixa já foi montada e não aceita mais trocas.")
    if now > _as_utc(box.swap_deadline):
        raise ConflictError("A janela de troca de 48 horas está encerrada.")

    item = next((candidate for candidate in box.items if candidate.id == item_id), None)
    if item is None:
        raise NotFoundError("Item não encontrado nesta caixa.")

    substitute = db.get(Product, substitute_id)
    if substitute is None or not substitute.is_active:
        raise NotFoundError("Produto substituto não encontrado.")
    if substitute.product_type != item.product.product_type:
        raise ConflictError("O substituto precisa ser do mesmo tipo do item trocado.")
    if any(candidate.product_id == substitute.id for candidate in box.items):
        raise ConflictError("Este produto já está na caixa.")

    profile = db.scalar(select(PalateProfile).where(PalateProfile.user_id == subscription.user_id))
    if profile is None:
        raise ConflictError("O assinante precisa configurar o perfil de paladar para trocar itens.")
    percent = compute_match_percent(
        _preferences(profile),
        _attributes(substitute),
    )
    if percent < MIN_SWAP_MATCH_PERCENT:
        raise ConflictError(
            f"Compatibilidade do substituto ({percent}%) abaixo do mínimo de {MIN_SWAP_MATCH_PERCENT}%."
        )

    db.add(BoxChange(box_id=box.id, removed_product_id=item.product_id, added_product_id=substitute.id, changed_at=now))
    item.product = substitute
    db.commit()
    db.refresh(box)
    return box


def advance_status(db: Session, box: Box, target: BoxStatus, now: datetime) -> Box:
    position = BOX_STATUS_ORDER.index(box.status)
    if position == len(BOX_STATUS_ORDER) - 1:
        raise ConflictError("A caixa já foi entregue.")
    expected = BOX_STATUS_ORDER[position + 1]
    if target != expected:
        raise ConflictError(f"A caixa só pode passar de {box.status} para {expected}.")

    db.add(BoxStatusChange(box_id=box.id, from_status=box.status, to_status=target, changed_at=now))
    box.status = target
    db.commit()
    db.refresh(box)
    return box


def list_status_changes(db: Session, box_id: int) -> list[BoxStatusChange]:
    statement = select(BoxStatusChange).where(BoxStatusChange.box_id == box_id).order_by(BoxStatusChange.id)
    return list(db.scalars(statement))


def delivered_product_ids(db: Session, user_id: int) -> set[int]:
    """Produtos que o assinante já recebeu em caixas entregues. Base do diário de degustação."""
    statement = (
        select(BoxItem.product_id)
        .join(Box, Box.id == BoxItem.box_id)
        .join(Subscription, Subscription.id == Box.subscription_id)
        .where(Subscription.user_id == user_id, Box.status == BoxStatus.ENTREGUE)
    )
    return set(db.scalars(statement))


def _count_boxes(db: Session, subscription_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Box).where(Box.subscription_id == subscription_id)) or 0


def _preferences(profile: PalateProfile) -> dict[str, int]:
    return {d: getattr(profile, d) for d in ("acidity", "body", "sweetness", "intensity", "complexity")}


def _attributes(product: Product) -> dict[str, int]:
    return {d: getattr(product, d) for d in ("acidity", "body", "sweetness", "intensity", "complexity")}
