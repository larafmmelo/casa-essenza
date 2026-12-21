from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.experience import BrewRecipe, PlaylistTrack
from app.schemas.experience import BrewRecipePublic, PlaylistTrackPublic

router = APIRouter(tags=["experience"])
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/products/{product_id}/brew-recipe", response_model=BrewRecipePublic)
def read_brew_recipe(product_id: int, db: DbSession) -> BrewRecipe:
    # Rota pública: a receita é informação de preparo do produto.
    recipe = db.scalar(select(BrewRecipe).where(BrewRecipe.product_id == product_id))
    if recipe is None:
        raise NotFoundError("Este produto não tem receita de extração cadastrada.")
    return recipe


@router.get("/playlist/tracks", response_model=list[PlaylistTrackPublic])
def list_tracks(db: DbSession, occasion: Annotated[str | None, Query(max_length=40)] = None) -> list[PlaylistTrack]:
    statement = select(PlaylistTrack).order_by(PlaylistTrack.id)
    if occasion:
        statement = statement.where(PlaylistTrack.occasion == occasion)
    return list(db.scalars(statement))
