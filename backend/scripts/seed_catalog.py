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
            if db.scalar(select(Product).where(Product.name == item["name"])) is not None:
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
                )
            )
            created += 1

        db.commit()

    logger.info("Catálogo de demonstração: %d produto(s) novo(s).", created)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
