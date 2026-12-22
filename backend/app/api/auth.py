from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.clock import now_utc
from app.core.database import get_db
from app.core.exceptions import InvalidCredentialsError
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserPublic
from app.services.login_limiter import login_limiter
from app.services.user_service import authenticate_user, create_user, normalize_email

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserPublic, status_code=201)
def register(data: UserCreate, db: Annotated[Session, Depends(get_db)]) -> User:
    return create_user(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    key = normalize_email(data.email)
    now = now_utc()
    login_limiter.ensure_allowed(key, now)
    try:
        user = authenticate_user(db, data.email, data.password)
    except InvalidCredentialsError:
        login_limiter.record_failure(key, now)
        raise
    login_limiter.reset(key)
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserPublic)
def read_current_user(user: Annotated[User, Depends(get_current_user)]) -> User:
    return user
