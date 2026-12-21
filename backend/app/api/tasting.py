from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.tasting import TastingEntry
from app.models.user import User
from app.schemas.tasting import TastingCreate, TastingPublic, TastingUpdate
from app.services import tasting_service

router = APIRouter(prefix="/tasting-notes", tags=["tasting"])
CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


def get_upload_root() -> Path:
    return Path(get_settings().upload_dir)


UploadRoot = Annotated[Path, Depends(get_upload_root)]


def _public(entry: TastingEntry) -> TastingPublic:
    public = TastingPublic.model_validate(entry)
    return public.model_copy(update={"has_photo": entry.photo_path is not None})


@router.post("", response_model=TastingPublic, status_code=status.HTTP_201_CREATED)
def create_entry(data: TastingCreate, user: CurrentUser, db: DbSession) -> TastingPublic:
    return _public(tasting_service.create_entry(db, user, data.model_dump()))


@router.get("", response_model=list[TastingPublic])
def list_entries(
    user: CurrentUser,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[TastingPublic]:
    return [_public(entry) for entry in tasting_service.list_entries(db, user.id, limit, offset)]


@router.get("/{entry_id}", response_model=TastingPublic)
def read_entry(entry_id: int, user: CurrentUser, db: DbSession) -> TastingPublic:
    return _public(tasting_service.get_entry_for_user(db, entry_id, user))


@router.patch("/{entry_id}", response_model=TastingPublic)
def update_entry(entry_id: int, data: TastingUpdate, user: CurrentUser, db: DbSession) -> TastingPublic:
    entry = tasting_service.get_entry_for_user(db, entry_id, user)
    changes = data.model_dump(exclude_unset=True)
    return _public(tasting_service.update_entry(db, entry, changes))


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(entry_id: int, user: CurrentUser, db: DbSession, upload_root: UploadRoot) -> Response:
    entry = tasting_service.get_entry_for_user(db, entry_id, user)
    tasting_service.delete_entry(db, entry, upload_root)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{entry_id}/photo", response_model=TastingPublic)
def upload_photo(
    entry_id: int,
    user: CurrentUser,
    db: DbSession,
    upload_root: UploadRoot,
    file: Annotated[UploadFile, File()],
) -> TastingPublic:
    entry = tasting_service.get_entry_for_user(db, entry_id, user)
    # Lê até o limite + 1 byte: se vier mais que isso, o serviço recusa sem carregar o arquivo inteiro.
    content = file.file.read(tasting_service.MAX_PHOTO_BYTES + 1)
    return _public(tasting_service.save_photo(db, entry, content, upload_root))


@router.get("/{entry_id}/photo")
def read_photo(entry_id: int, user: CurrentUser, db: DbSession, upload_root: UploadRoot) -> FileResponse:
    entry = tasting_service.get_entry_for_user(db, entry_id, user)
    path = tasting_service.photo_file(entry, upload_root)
    return FileResponse(path, media_type=tasting_service.media_type_for(path))
