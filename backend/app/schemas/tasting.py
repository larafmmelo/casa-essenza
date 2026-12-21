from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ProductPublic


class TastingCreate(BaseModel):
    product_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    sensory_notes: str = Field(default="", max_length=1000)
    occasion: str = Field(default="", max_length=80)
    companion: str = Field(default="", max_length=80)


class TastingUpdate(BaseModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    sensory_notes: str | None = Field(default=None, max_length=1000)
    occasion: str | None = Field(default=None, max_length=80)
    companion: str | None = Field(default=None, max_length=80)


class TastingPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product: ProductPublic
    rating: int
    sensory_notes: str
    occasion: str
    companion: str
    has_photo: bool = False
    created_at: datetime
    updated_at: datetime
