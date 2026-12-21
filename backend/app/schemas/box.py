from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.box import BoxStatus
from app.schemas.catalog import ProductPublic


class BoxItemPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product: ProductPublic


class BoxPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subscription_id: int
    edition_number: int
    status: BoxStatus
    curated_at: datetime
    swap_deadline: datetime
    # Calculado no momento da consulta: a janela de troca ainda está aberta?
    swap_open: bool = False
    items: list[BoxItemPublic]


class SwapInput(BaseModel):
    substitute_product_id: int = Field(gt=0)


class BoxStatusInput(BaseModel):
    status: BoxStatus


class BoxStatusChangePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status: BoxStatus | None
    to_status: BoxStatus
    changed_at: datetime
