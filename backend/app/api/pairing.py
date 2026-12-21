from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.product import ProductType
from app.schemas.catalog import ProductPublic
from app.schemas.pairing import PairingResponse, PairingSuggestionPublic
from app.services import pairing_service
from app.services.pairing_service import Dish, FlavorPreference, Occasion, TimeOfDay

router = APIRouter(prefix="/pairing", tags=["pairing"])
DbSession = Annotated[Session, Depends(get_db)]


def _public(suggestion: pairing_service.PairingSuggestion | None) -> PairingSuggestionPublic | None:
    if suggestion is None:
        return None
    return PairingSuggestionPublic(
        product=ProductPublic.model_validate(suggestion.product),
        match_percent=suggestion.match_percent,
        justification=suggestion.justification,
    )


@router.get("/recommendations", response_model=PairingResponse)
def recommendations(
    db: DbSession,
    occasion: Annotated[Occasion, Query()],
    dish: Annotated[Dish, Query()],
    time_of_day: Annotated[TimeOfDay, Query()],
    flavor: Annotated[FlavorPreference, Query()],
) -> PairingResponse:
    # Rota pública: a recomendação não depende de conta.
    picks = pairing_service.suggest(db, occasion, dish, time_of_day, flavor)
    return PairingResponse(
        wine=_public(picks[ProductType.WINE]),
        coffee=_public(picks[ProductType.COFFEE]),
    )
