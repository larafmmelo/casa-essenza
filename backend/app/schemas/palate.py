from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.catalog import ProductPublic, Score


class PalateProfileInput(BaseModel):
    acidity: Score
    body: Score
    sweetness: Score
    intensity: Score
    complexity: Score


class PalateProfilePublic(PalateProfileInput):
    model_config = ConfigDict(from_attributes=True)

    updated_at: datetime


class ProductMatchPublic(BaseModel):
    product: ProductPublic
    match_percent: int = Field(ge=0, le=100)
