from sqlalchemy.orm import sessionmaker

from app.models.user import User, UserRole
from app.schemas.auth import UserCreate
from app.services.user_service import ensure_admin, get_user_by_email
from tests.helpers import TEST_PASSWORD


def admin_data(password: str = TEST_PASSWORD) -> UserCreate:
    return UserCreate(full_name="Administradora", email="admin@example.com", password=password)


def test_ensure_admin_creates_admin_on_first_run(session_factory: sessionmaker) -> None:
    with session_factory() as db:
        admin, created = ensure_admin(db, admin_data())

    assert created is True
    assert admin.role == UserRole.ADMIN


def test_ensure_admin_is_idempotent_and_keeps_existing_password(session_factory: sessionmaker) -> None:
    with session_factory() as db:
        ensure_admin(db, admin_data(password=TEST_PASSWORD))
        first_hash = get_user_by_email(db, "admin@example.com").password_hash

    with session_factory() as db:
        admin, created = ensure_admin(db, admin_data(password="outra-senha-999"))

    assert created is False
    assert admin.password_hash == first_hash


def test_ensure_admin_does_not_create_duplicate_rows(session_factory: sessionmaker) -> None:
    with session_factory() as db:
        ensure_admin(db, admin_data())
    with session_factory() as db:
        ensure_admin(db, admin_data())

    with session_factory() as db:
        assert db.query(User).count() == 1
