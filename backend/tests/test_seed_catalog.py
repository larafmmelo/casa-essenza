from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.models.product import Product
from scripts import seed_catalog


def test_seed_catalog_is_idempotent(session_factory: sessionmaker, monkeypatch) -> None:
    monkeypatch.setattr(seed_catalog, "SessionLocal", session_factory)

    assert seed_catalog.main() == 0
    assert seed_catalog.main() == 0

    with session_factory() as db:
        product_count = db.scalar(select(func.count()).select_from(Product))
    assert product_count == len(seed_catalog.PRODUCTS)
