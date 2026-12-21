from pydantic import BaseModel

from app.schemas.catalog import ProductPublic


class PairingSuggestionPublic(BaseModel):
    product: ProductPublic
    match_percent: int
    justification: list[str]


class PairingResponse(BaseModel):
    wine: PairingSuggestionPublic | None
    coffee: PairingSuggestionPublic | None
