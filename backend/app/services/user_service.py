from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.auth import UserCreate

# Hash usado quando o e-mail não existe: a verificação leva o mesmo tempo nos dois casos,
# então um atacante não descobre quais contas existem medindo a resposta.
_DUMMY_PASSWORD_HASH = hash_password("senha-inexistente-para-comparacao")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def list_users(db: Session, limit: int, offset: int) -> list[User]:
    statement = select(User).order_by(User.id).limit(limit).offset(offset)
    return list(db.scalars(statement))


def create_user(db: Session, data: UserCreate, role: UserRole = UserRole.ASSINANTE) -> User:
    email = normalize_email(data.email)
    if get_user_by_email(db, email) is not None:
        raise EmailAlreadyRegisteredError()

    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password),
        role=role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        # Duas requisições com o mesmo e-mail podem passar pela checagem acima ao mesmo tempo;
        # o índice único do banco é a última barreira.
        db.rollback()
        raise EmailAlreadyRegisteredError() from error
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    if user is None:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        raise InvalidCredentialsError()
    if not verify_password(password, user.password_hash):
        raise InvalidCredentialsError()
    return user


def ensure_admin(db: Session, data: UserCreate) -> tuple[User, bool]:
    """Cria o administrador se ele ainda não existir.

    Retorna o usuário e um booleano dizendo se ele foi criado agora.
    Se já existir, não altera nome, senha nem perfil: o seed é seguro para repetir.
    """
    existing = get_user_by_email(db, data.email)
    if existing is not None:
        return existing, False
    return create_user(db, data, role=UserRole.ADMIN), True
