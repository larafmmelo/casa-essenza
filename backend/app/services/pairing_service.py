"""Pairing Studio: sugere vinho e café a partir de ocasião, prato, momento do dia e preferência.

O "perfil alvo" sai de regras fixas (documentadas em docs/regras-de-harmonizacao.md).
Depois, os produtos ativos são comparados a esse alvo pelo mesmo cálculo de compatibilidade da Palate Matrix.
"""

from dataclasses import dataclass, field
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import SENSORY_COLUMNS, Product, ProductType
from app.services.palate_service import compute_match_percent


class Occasion(StrEnum):
    JANTAR_SEXTA = "JANTAR_SEXTA"
    DOMINGO_CHUVOSO = "DOMINGO_CHUVOSO"
    TRABALHO_FOCADO = "TRABALHO_FOCADO"
    CAFE_MANHA_ESPECIAL = "CAFE_MANHA_ESPECIAL"


class Dish(StrEnum):
    MASSA = "MASSA"
    RISOTO_LIMAO = "RISOTO_LIMAO"
    CARNE_VERMELHA = "CARNE_VERMELHA"
    PEIXE = "PEIXE"
    SOBREMESA = "SOBREMESA"


class TimeOfDay(StrEnum):
    MANHA = "MANHA"
    TARDE = "TARDE"
    NOITE = "NOITE"


class FlavorPreference(StrEnum):
    LEVE = "LEVE"
    EQUILIBRADO = "EQUILIBRADO"
    INTENSO = "INTENSO"


# Perfil de partida para cada preferência de sabor.
FLAVOR_BASE: dict[FlavorPreference, dict[str, int]] = {
    FlavorPreference.LEVE: {"acidity": 75, "body": 30, "sweetness": 30, "intensity": 25, "complexity": 50},
    FlavorPreference.EQUILIBRADO: {"acidity": 60, "body": 55, "sweetness": 35, "intensity": 50, "complexity": 60},
    FlavorPreference.INTENSO: {"acidity": 45, "body": 85, "sweetness": 30, "intensity": 80, "complexity": 70},
}

# Cada regra soma ajustes às dimensões e gera uma frase de justificativa.
OCCASION_RULES: dict[Occasion, tuple[dict[str, int], str]] = {
    Occasion.JANTAR_SEXTA: ({"body": 10, "complexity": 10}, "Jantar de sexta-feira pede mais corpo e complexidade."),
    Occasion.DOMINGO_CHUVOSO: ({"sweetness": 10, "acidity": -5}, "Domingo chuvoso combina com doçura e acidez mais suave."),
    Occasion.TRABALHO_FOCADO: ({"complexity": -15, "intensity": 5}, "Trabalho focado pede sabor direto, sem muita complexidade."),
    Occasion.CAFE_MANHA_ESPECIAL: ({"acidity": 10, "sweetness": 5}, "Café da manhã especial pede frescor e um toque doce."),
}

DISH_RULES: dict[Dish, tuple[dict[str, int], str]] = {
    Dish.MASSA: ({"acidity": 10, "body": 5}, "Massas pedem acidez para equilibrar molhos."),
    Dish.RISOTO_LIMAO: ({"acidity": 20, "body": -10}, "Risoto de limão siciliano pede acidez alta e corpo leve."),
    Dish.CARNE_VERMELHA: ({"body": 20, "intensity": 15}, "Carne vermelha pede corpo e estrutura."),
    Dish.PEIXE: ({"acidity": 15, "body": -15}, "Peixe pede acidez e corpo leve."),
    Dish.SOBREMESA: ({"sweetness": 20}, "Sobremesas pedem doçura."),
}

TIME_RULES: dict[TimeOfDay, tuple[dict[str, int], str | None]] = {
    TimeOfDay.MANHA: ({"acidity": 5, "intensity": -5}, "Pela manhã, sabores mais leves e frescos."),
    TimeOfDay.TARDE: ({}, None),
    TimeOfDay.NOITE: ({"complexity": 10, "intensity": 5}, "À noite, sabores mais complexos."),
}


@dataclass(frozen=True)
class PairingSuggestion:
    product: Product
    match_percent: int
    justification: list[str] = field(default_factory=list)


def build_target_profile(
    flavor: FlavorPreference,
    occasion: Occasion,
    dish: Dish,
    time_of_day: TimeOfDay,
) -> tuple[dict[str, int], list[str]]:
    target = dict(FLAVOR_BASE[flavor])
    justification = [f"Preferência de sabor: {flavor.lower()}."]

    for adjustments, text in (OCCASION_RULES[occasion], DISH_RULES[dish], TIME_RULES[time_of_day]):
        for dimension, delta in adjustments.items():
            target[dimension] = max(0, min(100, target[dimension] + delta))
        if text:
            justification.append(text)
    return target, justification


def suggest(
    db: Session,
    occasion: Occasion,
    dish: Dish,
    time_of_day: TimeOfDay,
    flavor: FlavorPreference,
) -> dict[ProductType, PairingSuggestion | None]:
    target, justification = build_target_profile(flavor, occasion, dish, time_of_day)
    return {
        product_type: _best_for(db, product_type, target, justification)
        for product_type in (ProductType.WINE, ProductType.COFFEE)
    }


def _best_for(
    db: Session,
    product_type: ProductType,
    target: dict[str, int],
    justification: list[str],
) -> PairingSuggestion | None:
    statement = select(Product).where(Product.product_type == product_type, Product.is_active.is_(True))
    products = list(db.scalars(statement).unique())
    if not products:
        return None

    scored = [
        (compute_match_percent(target, {d: getattr(product, d) for d in SENSORY_COLUMNS}), product)
        for product in products
    ]
    percent, product = max(scored, key=lambda item: (item[0], -item[1].id))
    return PairingSuggestion(product=product, match_percent=percent, justification=list(justification))
