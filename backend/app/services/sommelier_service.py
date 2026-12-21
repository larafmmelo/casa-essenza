"""Sommelier com RAG por busca textual.

Recuperação: cada ficha técnica vira um conjunto de termos normalizados (sem acento, minúsculas).
A pergunta é comparada a esses termos, com dois reforços: o tipo (vinho ou café) e termos sensoriais
("doce", "leve", "intenso"...) que só pontuam quando o valor cadastrado é claramente alto ou baixo.

Geração: nesta versão não há modelo de linguagem. A resposta é montada só com os campos cadastrados
e declara que está no modo demonstrativo. Critérios que a ficha não registra (ex.: amargor) são informados,
e nunca inventados.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.palate_profile import PalateProfile
from app.models.product import Product, ProductType
from app.services.palate_service import list_matches

DEMO_MODE = "demonstracao"
TOP_K = 3

STOPWORDS = {
    "um", "uma", "de", "do", "da", "dos", "das", "e", "o", "a", "os", "as", "para", "com", "sem",
    "que", "qual", "quais", "quero", "um", "tem", "ter", "em", "no", "na", "por", "mais", "pouco",
    "meu", "minha", "meus", "minhas", "combina", "combinam", "algum", "alguma", "eu", "isso", "ou",
}

TYPE_WORDS: dict[str, ProductType] = {
    "vinho": ProductType.WINE, "vinhos": ProductType.WINE,
    "cafe": ProductType.COFFEE, "cafes": ProductType.COFFEE,
}
TYPE_LABEL = {ProductType.WINE: "vinho", ProductType.COFFEE: "café"}

# termo normalizado -> (dimensão, direção). "high" pontua se o valor for >= 70; "low", se <= 30.
SENSORY_TERMS: dict[str, tuple[str, str]] = {
    "leve": ("body", "low"), "leves": ("body", "low"),
    "encorpado": ("body", "high"), "encorpados": ("body", "high"), "corpo": ("body", "high"),
    "doce": ("sweetness", "high"), "doces": ("sweetness", "high"), "docura": ("sweetness", "high"),
    "acido": ("acidity", "high"), "acidez": ("acidity", "high"), "acida": ("acidity", "high"),
    "intenso": ("intensity", "high"), "intensa": ("intensity", "high"),
    "complexo": ("complexity", "high"), "complexa": ("complexity", "high"),
}

# Critérios que o catálogo não registra. Quando aparecem, a resposta diz isso em vez de inventar.
UNSUPPORTED_TERMS: dict[str, str] = {
    "amargor": "amargor", "amargo": "amargor", "amarga": "amargor", "amargos": "amargor",
}

HIGH_THRESHOLD = 70
LOW_THRESHOLD = 30
SENSORY_DIMENSIONS = ("acidity", "body", "sweetness", "intensity", "complexity")


def strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", strip_accents(text.lower()))


def document_terms(product: Product) -> set[str]:
    fields = [
        product.name,
        TYPE_LABEL[product.product_type],
        product.origin_country,
        product.region.name,
        product.region.country,
        product.producer.name,
        " ".join(product.tasting_notes),
        product.preparation,
        product.harmonization_suggestion,
    ]
    return set(tokenize(" ".join(fields)))


@dataclass(frozen=True)
class Hit:
    product: Product
    score: int


@dataclass
class SommelierAnswer:
    mode: str
    answer: str
    insufficient_data: bool
    sources: list[Product] = field(default_factory=list)
    unsupported_criteria: list[str] = field(default_factory=list)


def rank(products: list[Product], question: str) -> list[Hit]:
    tokens = tokenize(question)
    token_set = set(tokens)
    wanted_types = {TYPE_WORDS[t] for t in token_set if t in TYPE_WORDS}
    sensory = [SENSORY_TERMS[t] for t in token_set if t in SENSORY_TERMS]
    content_terms = {
        t for t in token_set
        if t not in STOPWORDS and t not in TYPE_WORDS and t not in SENSORY_TERMS and t not in UNSUPPORTED_TERMS
    }

    hits: list[Hit] = []
    for product in products:
        # Se a pergunta fala de vinho ou de café, o outro tipo não entra.
        if wanted_types and product.product_type not in wanted_types:
            continue
        score = len(content_terms & document_terms(product))
        if wanted_types:
            score += 1
        for dimension, direction in sensory:
            value = getattr(product, dimension)
            if (direction == "high" and value >= HIGH_THRESHOLD) or (direction == "low" and value <= LOW_THRESHOLD):
                score += 1
        if score > 0:
            hits.append(Hit(product=product, score=score))

    return sorted(hits, key=lambda hit: (-hit.score, hit.product.name))


def unsupported_criteria(question: str) -> list[str]:
    found = {UNSUPPORTED_TERMS[t] for t in tokenize(question) if t in UNSUPPORTED_TERMS}
    return sorted(found)


def answer(db: Session, question: str, profile: PalateProfile | None) -> SommelierAnswer:
    criteria = unsupported_criteria(question)
    token_set = set(tokenize(question))

    if "perfil" in token_set:
        return _answer_for_profile(db, profile, criteria)

    products = list(db.scalars(select(Product).where(Product.is_active.is_(True))).unique())
    top = rank(products, question)[:TOP_K]
    if not top:
        return SommelierAnswer(
            mode=DEMO_MODE,
            answer="Não encontrei fichas no catálogo que respondam a esta pergunta.",
            insufficient_data=True,
            unsupported_criteria=criteria,
        )

    lines = [_describe(hit.product) for hit in top]
    return SommelierAnswer(
        mode=DEMO_MODE,
        answer=_compose(lines, criteria),
        insufficient_data=False,
        sources=[hit.product for hit in top],
        unsupported_criteria=criteria,
    )


def _answer_for_profile(db: Session, profile: PalateProfile | None, criteria: list[str]) -> SommelierAnswer:
    if profile is None:
        return SommelierAnswer(
            mode=DEMO_MODE,
            answer="Ainda não tenho o seu perfil de paladar. Configure-o para receber sugestões personalizadas.",
            insufficient_data=True,
            unsupported_criteria=criteria,
        )
    ranked = list_matches(db, profile, None)[:TOP_K]
    if not ranked:
        return SommelierAnswer(
            mode=DEMO_MODE,
            answer="Não há produtos ativos no catálogo para comparar com o seu perfil.",
            insufficient_data=True,
            unsupported_criteria=criteria,
        )
    lines = [f"{_describe(product)} Compatibilidade com o seu perfil: {percent}%." for product, percent in ranked]
    return SommelierAnswer(
        mode=DEMO_MODE,
        answer=_compose(lines, criteria),
        insufficient_data=False,
        sources=[product for product, _ in ranked],
        unsupported_criteria=criteria,
    )


def _describe(product: Product) -> str:
    notes = ", ".join(product.tasting_notes) if product.tasting_notes else "sem notas cadastradas"
    harmonization = product.harmonization_suggestion or "nenhuma sugestão de harmonização cadastrada"
    return (
        f"{product.name} ({TYPE_LABEL[product.product_type]}, {product.region.name}): "
        f"notas de prova: {notes}. Harmonização: {harmonization}."
    )


def _compose(lines: list[str], criteria: list[str]) -> str:
    parts = ["Com base nas fichas cadastradas:"] + [f"- {line}" for line in lines]
    for criterion in criteria:
        parts.append(f"A ficha não registra {criterion}, então não avalio este critério.")
    parts.append("Resposta no modo demonstrativo: montada a partir das fichas, sem modelo de linguagem.")
    return "\n".join(parts)
