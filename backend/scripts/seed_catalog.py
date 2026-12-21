"""Carrega um catálogo de demonstração com DADOS FICTÍCIOS.

Produtores, notas e fichas são inventados para desenvolvimento e testes. Regiões são
regiões geográficas reais, mas os produtores e os lotes não correspondem a produtores reais.

Uso (a partir da pasta backend, com as migrações aplicadas):
    python -m scripts.seed_catalog

Pode ser executado várias vezes: itens que já existem pelo nome são pulados.
"""

import logging
import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.experience import BrewRecipe, PlaylistTrack
from app.models.producer import Producer
from app.models.product import Product, ProductType
from app.models.region import Region

logger = logging.getLogger("seed_catalog")

REGIONS = [
    {"name": "Douro", "country": "Portugal"},
    {"name": "Vale do Mosela", "country": "Alemanha"},
    {"name": "Toscana", "country": "Itália"},
    {"name": "Sul de Minas", "country": "Brasil"},
    {"name": "Yirgacheffe", "country": "Etiópia"},
    {"name": "Huila", "country": "Colômbia"},
]

PRODUCERS = ["Quinta do Vale Alfa", "Vinícola Monte Ômega", "Poggio Gama", "Fazenda Cerrado Beta", "Estação Delta", "Sítio Épsilon"]

PRODUCTS = [
    {
        "product_type": ProductType.WINE,
        "name": "Syrah Reserva Alfa",
        "producer": "Quinta do Vale Alfa",
        "region": "Douro",
        "origin_country": "Portugal",
        "lot_or_vintage": "Safra 2021",
        "tasting_notes": ["Amora", "Tabaco curado", "Pimenta-do-reino"],
        "preparation": "Servir entre 16 e 18 °C; oxigenar por 20 minutos.",
        "acidity": 55, "body": 80, "sweetness": 15, "intensity": 70, "complexity": 75,
    },
    {
        "product_type": ProductType.WINE,
        "name": "Riesling Seco Ômega",
        "producer": "Vinícola Monte Ômega",
        "region": "Vale do Mosela",
        "origin_country": "Alemanha",
        "lot_or_vintage": "Safra 2023",
        "tasting_notes": ["Limão siciliano", "Flor de laranjeira", "Mineral"],
        "preparation": "Servir entre 8 e 10 °C.",
        "acidity": 85, "body": 35, "sweetness": 20, "intensity": 15, "complexity": 50,
    },
    {
        "product_type": ProductType.WINE,
        "name": "Sangiovese Gama",
        "producer": "Poggio Gama",
        "region": "Toscana",
        "origin_country": "Itália",
        "lot_or_vintage": "Safra 2022",
        "tasting_notes": ["Cereja", "Terra úmida", "Ervas secas"],
        "preparation": "Servir entre 14 e 16 °C.",
        "acidity": 80, "body": 65, "sweetness": 10, "intensity": 60, "complexity": 70,
    },
    {
        "product_type": ProductType.COFFEE,
        "name": "Cerrado Natural Beta",
        "producer": "Fazenda Cerrado Beta",
        "region": "Sul de Minas",
        "origin_country": "Brasil",
        "lot_or_vintage": "Lote 07",
        "tasting_notes": ["Chocolate ao leite", "Caramelo", "Frutas secas"],
        "preparation": "V60: 15 g para 250 ml, água a 93 °C, em 3 etapas.",
        "acidity": 40, "body": 70, "sweetness": 75, "intensity": 45, "complexity": 45,
    },
    {
        "product_type": ProductType.COFFEE,
        "name": "Etíope Lavado Delta",
        "producer": "Estação Delta",
        "region": "Yirgacheffe",
        "origin_country": "Etiópia",
        "lot_or_vintage": "Lote 12",
        "tasting_notes": ["Bergamota", "Jasmim", "Mel"],
        "preparation": "V60: 15 g para 250 ml, água a 92 °C, em 3 etapas.",
        "acidity": 85, "body": 40, "sweetness": 60, "intensity": 25, "complexity": 85,
    },
    {
        "product_type": ProductType.COFFEE,
        "name": "Colombiano Torra Escura Épsilon",
        "producer": "Sítio Épsilon",
        "region": "Huila",
        "origin_country": "Colômbia",
        "lot_or_vintage": "Lote 03",
        "tasting_notes": ["Cacau amargo", "Defumado", "Nozes"],
        "preparation": "Prensa francesa: 30 g para 500 ml, água a 90 °C.",
        "acidity": 25, "body": 90, "sweetness": 35, "intensity": 85, "complexity": 30,
    },
]


# Sugestão curta de harmonização (texto de catálogo, dados fictícios).
HARMONIZATION_BY_PRODUCT = {
    "Syrah Reserva Alfa": "Carnes vermelhas grelhadas e queijos curados.",
    "Riesling Seco Ômega": "Peixes leves e risoto de limão siciliano.",
    "Sangiovese Gama": "Massas com molho de tomate e pratos com ervas.",
    "Cerrado Natural Beta": "Sobremesas de chocolate e cafés da manhã com frutas.",
    "Etíope Lavado Delta": "Cafés da manhã leves e sobremesas com frutas vermelhas.",
    "Colombiano Torra Escura Épsilon": "Sobremesas com caramelo e cafés depois do jantar.",
}

# Receitas de extração dos cafés de filtro e prensa francesa (valores de referência para o timer).
BREW_RECIPES = {
    "Cerrado Natural Beta": {
        "method": "V60",
        "coffee_grams": 15,
        "water_ml": 250,
        "steps": [
            {"name": "Pré-infusão", "seconds": 30, "water_ml": 40},
            {"name": "Primeira despejada", "seconds": 45, "water_ml": 110},
            {"name": "Despejada final", "seconds": 60, "water_ml": 100},
        ],
    },
    "Etíope Lavado Delta": {
        "method": "V60",
        "coffee_grams": 15,
        "water_ml": 250,
        "steps": [
            {"name": "Pré-infusão", "seconds": 30, "water_ml": 40},
            {"name": "Primeira despejada", "seconds": 45, "water_ml": 110},
            {"name": "Despejada final", "seconds": 60, "water_ml": 100},
        ],
    },
    "Colombiano Torra Escura Épsilon": {
        "method": "Prensa francesa",
        "coffee_grams": 30,
        "water_ml": 500,
        "steps": [
            {"name": "Infusão", "seconds": 240, "water_ml": 500},
            {"name": "Remover a espuma e servir", "seconds": 30, "water_ml": 0},
        ],
    },
}

# Faixas de DEMONSTRAÇÃO: títulos e artistas fictícios, sem áudio e sem link.
PLAYLIST_TRACKS = [
    {"title": "Faixa de demonstração 1", "artist": "Artista fictício", "occasion": "JANTAR_SEXTA"},
    {"title": "Faixa de demonstração 2", "artist": "Artista fictício", "occasion": "DOMINGO_CHUVOSO"},
    {"title": "Faixa de demonstração 3", "artist": "Artista fictício", "occasion": "TRABALHO_FOCADO"},
    {"title": "Faixa de demonstração 4", "artist": "Artista fictício", "occasion": "CAFE_MANHA_ESPECIAL"},
]


def main() -> int:
    with SessionLocal() as db:
        regions = {}
        for item in REGIONS:
            region = db.scalar(select(Region).where(Region.name == item["name"]))
            if region is None:
                region = Region(**item)
                db.add(region)
                db.flush()
            regions[item["name"]] = region

        producers = {}
        for name in PRODUCERS:
            producer = db.scalar(select(Producer).where(Producer.name == name))
            if producer is None:
                producer = Producer(name=name)
                db.add(producer)
                db.flush()
            producers[name] = producer

        created = 0
        for item in PRODUCTS:
            existing = db.scalar(select(Product).where(Product.name == item["name"]))
            if existing is not None:
                # Preenche a harmonização só quando estiver vazia: não sobrescreve edições do administrador.
                if not existing.harmonization_suggestion:
                    existing.harmonization_suggestion = HARMONIZATION_BY_PRODUCT.get(item["name"], "")
                continue
            data = {
                key: value
                for key, value in item.items()
                if key not in ("producer", "region")
            }
            db.add(
                Product(
                    **data,
                    producer_id=producers[item["producer"]].id,
                    region_id=regions[item["region"]].id,
                    harmonization_suggestion=HARMONIZATION_BY_PRODUCT.get(item["name"], ""),
                )
            )
            created += 1

        db.flush()
        for name, recipe in BREW_RECIPES.items():
            product = db.scalar(select(Product).where(Product.name == name))
            if product is not None and db.scalar(select(BrewRecipe).where(BrewRecipe.product_id == product.id)) is None:
                db.add(BrewRecipe(product_id=product.id, **recipe))

        tracks_created = 0
        for track in PLAYLIST_TRACKS:
            if db.scalar(select(PlaylistTrack).where(PlaylistTrack.title == track["title"])) is None:
                db.add(PlaylistTrack(**track, is_demonstration=True))
                tracks_created += 1

        db.commit()

    logger.info(
        "Catálogo de demonstração: %d produto(s) novo(s), %d faixa(s) de demonstração nova(s).",
        created,
        tracks_created,
    )
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
