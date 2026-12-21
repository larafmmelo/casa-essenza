from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.catalog import ProductPublic
from app.schemas.sommelier import SommelierAnswerPublic, SommelierQuestion
from app.services import sommelier_service
from app.services.palate_service import get_profile_or_none

router = APIRouter(prefix="/sommelier", tags=["sommelier"])
CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.post("/ask", response_model=SommelierAnswerPublic)
def ask(data: SommelierQuestion, user: CurrentUser, db: DbSession) -> SommelierAnswerPublic:
    result = sommelier_service.answer(db, data.question, get_profile_or_none(db, user))
    return SommelierAnswerPublic(
        mode=result.mode,
        answer=result.answer,
        insufficient_data=result.insufficient_data,
        sources=[ProductPublic.model_validate(product) for product in result.sources],
        unsupported_criteria=result.unsupported_criteria,
    )
