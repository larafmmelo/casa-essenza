"""Diário de degustação (Archive Log): registros, edição e fotos validadas pelo conteúdo do arquivo."""

import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.models.tasting import TastingEntry
from app.models.user import User
from app.services.box_service import delivered_product_ids

MAX_PHOTO_BYTES = 3 * 1024 * 1024

# O tipo vem dos primeiros bytes do arquivo (assinatura), nunca do nome ou do cabeçalho enviado pelo cliente.
_SIGNATURES: tuple[tuple[bytes, str, str], ...] = (
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
)
MEDIA_TYPES_BY_SUFFIX = {".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def detect_image(content: bytes) -> tuple[str, str] | None:
    """Devolve (tipo MIME, extensão) se o conteúdo for JPEG, PNG ou WEBP; senão None."""
    for magic, mime, suffix in _SIGNATURES:
        if content.startswith(magic):
            return mime, suffix
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


def create_entry(db: Session, user: User, data: dict) -> TastingEntry:
    if data["product_id"] not in delivered_product_ids(db, user.id):
        raise ConflictError("Só é possível registrar degustações de produtos recebidos em caixas entregues.")
    entry = TastingEntry(user_id=user.id, **data)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def list_entries(db: Session, user_id: int, limit: int, offset: int) -> list[TastingEntry]:
    statement = (
        select(TastingEntry)
        .where(TastingEntry.user_id == user_id)
        .order_by(TastingEntry.created_at.desc(), TastingEntry.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).unique())


def get_entry_for_user(db: Session, entry_id: int, user: User) -> TastingEntry:
    entry = db.get(TastingEntry, entry_id)
    # Registro de outro usuário responde 404, como se não existisse.
    if entry is None or entry.user_id != user.id:
        raise NotFoundError("Registro de degustação não encontrado.")
    return entry


def update_entry(db: Session, entry: TastingEntry, changes: dict) -> TastingEntry:
    for field, value in changes.items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


def save_photo(db: Session, entry: TastingEntry, content: bytes, upload_root: Path) -> TastingEntry:
    if len(content) > MAX_PHOTO_BYTES:
        raise AppError(413, "A foto excede o limite de 3 MB.")
    detected = detect_image(content)
    if detected is None:
        raise AppError(422, "Formato de imagem não suportado. Use JPEG, PNG ou WEBP.")
    _, suffix = detected

    relative_path = f"{entry.user_id}/{uuid.uuid4().hex}{suffix}"
    target = upload_root / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)

    previous = entry.photo_path
    entry.photo_path = relative_path
    db.commit()
    db.refresh(entry)
    if previous:
        _remove_file(upload_root / previous)
    return entry


def delete_entry(db: Session, entry: TastingEntry, upload_root: Path) -> None:
    photo = entry.photo_path
    db.delete(entry)
    db.commit()
    # Só apaga a foto depois que o registro saiu do banco; assim não sobra registro apontando para arquivo removido.
    if photo:
        _remove_file(upload_root / photo)


def photo_file(entry: TastingEntry, upload_root: Path) -> Path:
    if not entry.photo_path:
        raise NotFoundError("Este registro não tem foto.")
    return upload_root / entry.photo_path


def media_type_for(path: Path) -> str:
    return MEDIA_TYPES_BY_SUFFIX.get(path.suffix.lower(), "application/octet-stream")


def _remove_file(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        # Arquivo já removido (ex.: limpeza anterior interrompida). O registro já saiu do banco,
        # então não há o que recuperar e não há motivo para falhar a requisição.
        return
