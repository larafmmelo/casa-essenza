from collections.abc import Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.models.producer import Producer
from app.models.product import Product, ProductType
from app.models.region import Region


def list_products(
    db: Session,
    limit: int,
    offset: int,
    product_type: ProductType | None = None,
    include_inactive: bool = False,
) -> list[Product]:
    statement = select(Product).order_by(Product.name, Product.id)
    if product_type is not None:
        statement = statement.where(Product.product_type == product_type)
    if not include_inactive:
        statement = statement.where(Product.is_active.is_(True))
    return list(db.scalars(statement.limit(limit).offset(offset)).unique())


def get_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise NotFoundError("Produto não encontrado.")
    return product


def create_product(db: Session, data: Mapping[str, Any]) -> Product:
    _ensure_references_exist(db, data["producer_id"], data["region_id"])
    product = Product(**data)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(db: Session, product: Product, changes: Mapping[str, Any]) -> Product:
    if "producer_id" in changes or "region_id" in changes:
        _ensure_references_exist(
            db,
            changes.get("producer_id", product.producer_id),
            changes.get("region_id", product.region_id),
        )
    for field, value in changes.items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


def deactivate_product(db: Session, product: Product) -> None:
    # Desativar em vez de apagar: produtos já entregues a assinantes continuam com histórico válido.
    product.is_active = False
    db.commit()


def create_producer(db: Session, name: str) -> Producer:
    producer = Producer(name=name.strip())
    db.add(producer)
    _commit_unique(db, "Já existe um produtor com este nome.")
    db.refresh(producer)
    return producer


def list_producers(db: Session) -> list[Producer]:
    return list(db.scalars(select(Producer).order_by(Producer.name)))


def create_region(db: Session, name: str, country: str) -> Region:
    region = Region(name=name.strip(), country=country.strip())
    db.add(region)
    _commit_unique(db, "Já existe uma região com este nome.")
    db.refresh(region)
    return region


def list_regions(db: Session) -> list[Region]:
    return list(db.scalars(select(Region).order_by(Region.name)))


def _ensure_references_exist(db: Session, producer_id: int, region_id: int) -> None:
    if db.get(Producer, producer_id) is None:
        raise NotFoundError("Produtor não encontrado.")
    if db.get(Region, region_id) is None:
        raise NotFoundError("Região não encontrada.")


def _commit_unique(db: Session, message: str) -> None:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError(409, message) from error
