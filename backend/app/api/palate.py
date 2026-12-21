from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.palate_profile import PalateProfile
from app.models.product import ProductType
from app.models.user import User
from app.schemas.catalog import ProductPublic
from app.schemas.palate import PalateProfileInput, PalateProfilePublic, ProductMatchPublic
from app.services import palate_service

router = APIRouter(prefix="/palate-profile", tags=["palate"])
CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=PalateProfilePublic)
def read_profile(user: CurrentUser, db: DbSession) -> PalateProfile:
    return palate_service.get_profile(db, user)


@router.put("", response_model=PalateProfilePublic)
def save_profile(data: PalateProfileInput, user: CurrentUser, db: DbSession) -> PalateProfile:
    return palate_service.save_profile(db, user, data)


@router.get("/matches", response_model=list[ProductMatchPublic])
def read_matches(
    user: CurrentUser,
    db: DbSession,
    product_type: Annotated[ProductType | None, Query()] = None,
) -> list[ProductMatchPublic]:
    profile = palate_service.get_profile(db, user)
    matches = palate_service.list_matches(db, profile, product_type)
    return [
        ProductMatchPublic(product=ProductPublic.model_validate(product), match_percent=percent)
        for product, percent in matches
    ]
