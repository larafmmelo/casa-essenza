"""Regras do Palate Matrix: perfil sensorial do assinante e cálculo de compatibilidade.

Regra de compatibilidade (documentada em docs/regras-de-compatibilidade.md):
para cada dimensão, a similaridade é 1 - |preferência - atributo| / 100.
O percentual de match é a média das similaridades das cinco dimensões, arredondada.
Todas as dimensões têm o mesmo peso.
"""

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.palate_profile import PalateProfile
from app.models.product import SENSORY_COLUMNS, Product, ProductType
from app.models.user import User
from app.schemas.palate import PalateProfileInput

MAX_SCORE = 100


def compute_match_percent(preferences: Mapping[str, int], attributes: Mapping[str, int]) -> int:
    similarities = [
        1 - abs(preferences[dimension] - attributes[dimension]) / MAX_SCORE
        for dimension in SENSORY_COLUMNS
    ]
    return round(100 * sum(similarities) / len(similarities))


def get_profile(db: Session, user: User) -> PalateProfile:
    profile = db.scalar(select(PalateProfile).where(PalateProfile.user_id == user.id))
    if profile is None:
        raise NotFoundError("Perfil de paladar ainda não configurado.")
    return profile


def save_profile(db: Session, user: User, data: PalateProfileInput) -> PalateProfile:
    """Cria ou atualiza o perfil do usuário (upsert)."""
    profile = db.scalar(select(PalateProfile).where(PalateProfile.user_id == user.id))
    if profile is None:
        profile = PalateProfile(user_id=user.id)
        db.add(profile)

    for dimension, value in data.model_dump().items():
        setattr(profile, dimension, value)
    db.commit()
    db.refresh(profile)
    return profile


def list_matches(
    db: Session,
    profile: PalateProfile,
    product_type: ProductType | None,
) -> list[tuple[Product, int]]:
    """Produtos ativos com o percentual de compatibilidade, do mais para o menos compatível."""
    statement = select(Product).where(Product.is_active.is_(True))
    if product_type is not None:
        statement = statement.where(Product.product_type == product_type)

    preferences = {dimension: getattr(profile, dimension) for dimension in SENSORY_COLUMNS}
    scored = [
        (product, compute_match_percent(preferences, {d: getattr(product, d) for d in SENSORY_COLUMNS}))
        for product in db.scalars(statement).unique()
    ]
    # Desempate por nome para a ordem ser estável entre execuções.
    return sorted(scored, key=lambda item: (-item[1], item[0].name))


def get_profile_or_none(db: Session, user: User) -> PalateProfile | None:
    """Perfil do usuário ou None. Usado por rotas que se adaptam ao perfil quando ele existe."""
    return db.scalar(select(PalateProfile).where(PalateProfile.user_id == user.id))
