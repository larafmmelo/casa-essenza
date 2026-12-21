from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.models.product import ProductType

Score = Annotated[int, Field(ge=0, le=100)]


class ProducerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)


class ProducerPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class RegionCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    country: str = Field(min_length=2, max_length=80)


class RegionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    country: str


class ProductCreate(BaseModel):
    product_type: ProductType
    name: str = Field(min_length=2, max_length=160)
    producer_id: int = Field(gt=0)
    region_id: int = Field(gt=0)
    origin_country: str = Field(min_length=2, max_length=80)
    lot_or_vintage: str = Field(min_length=1, max_length=40)
    tasting_notes: list[str] = Field(min_length=1, max_length=10)
    preparation: str = Field(min_length=3, max_length=200)
    harmonization_suggestion: str = Field(default="", max_length=200)
    acidity: Score
    body: Score
    sweetness: Score
    intensity: Score
    complexity: Score
    is_active: bool = True


class ProductUpdate(BaseModel):
    # Todos os campos são opcionais: só os enviados são alterados.
    product_type: ProductType | None = None
    name: str | None = Field(default=None, min_length=2, max_length=160)
    producer_id: int | None = Field(default=None, gt=0)
    region_id: int | None = Field(default=None, gt=0)
    origin_country: str | None = Field(default=None, min_length=2, max_length=80)
    lot_or_vintage: str | None = Field(default=None, min_length=1, max_length=40)
    tasting_notes: list[str] | None = Field(default=None, min_length=1, max_length=10)
    preparation: str | None = Field(default=None, min_length=3, max_length=200)
    harmonization_suggestion: str | None = Field(default=None, max_length=200)
    acidity: Score | None = None
    body: Score | None = None
    sweetness: Score | None = None
    intensity: Score | None = None
    complexity: Score | None = None
    is_active: bool | None = None


class ProductPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_type: ProductType
    name: str
    producer: ProducerPublic
    region: RegionPublic
    origin_country: str
    lot_or_vintage: str
    tasting_notes: list[str]
    preparation: str
    harmonization_suggestion: str
    acidity: int
    body: int
    sweetness: int
    intensity: int
    complexity: int
    is_active: bool
