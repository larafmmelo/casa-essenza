from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.product import Product, ProductType
from app.models.user import User, UserRole
from app.schemas.catalog import (
    ProducerCreate,
    ProducerPublic,
    ProductCreate,
    ProductPublic,
    ProductUpdate,
    RegionCreate,
    RegionPublic,
)
from app.services import catalog_service

router = APIRouter(tags=["catalog"])
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/products", response_model=list[ProductPublic])
def list_products(
    db: DbSession,
    product_type: Annotated[ProductType | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Product]:
    return catalog_service.list_products(db, limit=limit, offset=offset, product_type=product_type)


@router.get("/products/{product_id}", response_model=ProductPublic)
def read_product(product_id: int, db: DbSession) -> Product:
    product = catalog_service.get_product(db, product_id)
    # Produto desativado some do catálogo público, como se nunca tivesse existido.
    if not product.is_active:
        raise NotFoundError("Produto não encontrado.")
    return product


@router.post("/products", response_model=ProductPublic, status_code=status.HTTP_201_CREATED)
def create_product(data: ProductCreate, _admin: AdminUser, db: DbSession) -> Product:
    return catalog_service.create_product(db, data.model_dump())


@router.patch("/products/{product_id}", response_model=ProductPublic)
def update_product(product_id: int, data: ProductUpdate, _admin: AdminUser, db: DbSession) -> Product:
    product = catalog_service.get_product(db, product_id)
    return catalog_service.update_product(db, product, data.model_dump(exclude_unset=True))


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_product(product_id: int, _admin: AdminUser, db: DbSession) -> Response:
    product = catalog_service.get_product(db, product_id)
    catalog_service.deactivate_product(db, product)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/producers", response_model=list[ProducerPublic])
def list_producers(db: DbSession):
    return catalog_service.list_producers(db)


@router.post("/producers", response_model=ProducerPublic, status_code=status.HTTP_201_CREATED)
def create_producer(data: ProducerCreate, _admin: AdminUser, db: DbSession):
    return catalog_service.create_producer(db, data.name)


@router.get("/regions", response_model=list[RegionPublic])
def list_regions(db: DbSession):
    return catalog_service.list_regions(db)


@router.post("/regions", response_model=RegionPublic, status_code=status.HTTP_201_CREATED)
def create_region(data: RegionCreate, _admin: AdminUser, db: DbSession):
    return catalog_service.create_region(db, data.name, data.country)
