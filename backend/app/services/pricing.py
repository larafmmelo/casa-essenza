"""Preços e simulador de assinatura.

Todos os valores são FICTÍCIOS e estão em centavos de real. Servem para demonstração.

Regras:
- Cada caixa tem um valor base de produtos, conforme o plano.
- A periodicidade dá desconto sobre os produtos: mensal 0%, semestral 10%, anual 15%.
- O frete é cobrado por caixa.
- Cada ciclo cobra uma caixa por mês coberto: mensal = 1 caixa, semestral = 6, anual = 12.
- O desconto é arredondado para baixo, em centavos inteiros.
"""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date

from app.models.subscription import BillingFrequency, SubscriptionPlan

BASE_BOX_PRICE_CENTS = {
    SubscriptionPlan.WINE: 16900,
    SubscriptionPlan.COFFEE: 9900,
    SubscriptionPlan.DUO: 24900,
}

SHIPPING_PER_BOX_CENTS = 2990

MONTHS_PER_FREQUENCY = {
    BillingFrequency.MONTHLY: 1,
    BillingFrequency.SEMIANNUAL: 6,
    BillingFrequency.ANNUAL: 12,
}

DISCOUNT_PERCENT_BY_FREQUENCY = {
    BillingFrequency.MONTHLY: 0,
    BillingFrequency.SEMIANNUAL: 10,
    BillingFrequency.ANNUAL: 15,
}

BOX_DESCRIPTION = {
    SubscriptionPlan.WINE: "1 garrafa de vinho selecionada para o seu perfil de paladar, por mês.",
    SubscriptionPlan.COFFEE: "1 pacote de café especial selecionado para o seu perfil de paladar, por mês.",
    SubscriptionPlan.DUO: "1 garrafa de vinho e 1 pacote de café especial, selecionados para o seu perfil, por mês.",
}


@dataclass(frozen=True)
class SubscriptionQuote:
    plan: SubscriptionPlan
    frequency: BillingFrequency
    products_cents: int
    discount_cents: int
    shipping_cents: int
    box_total_cents: int
    boxes_per_cycle: int
    cycle_total_cents: int
    next_billing_date: date


def add_months(value: date, months: int) -> date:
    """Soma meses a uma data. Se o dia não existir no mês de destino, usa o último dia do mês."""
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    last_day = monthrange(year, month)[1]
    return date(year, month, min(value.day, last_day))


def build_quote(plan: SubscriptionPlan, frequency: BillingFrequency, start_date: date) -> SubscriptionQuote:
    products_cents = BASE_BOX_PRICE_CENTS[plan]
    discount_cents = _discount_cents(products_cents, frequency)
    box_total_cents = products_cents - discount_cents + SHIPPING_PER_BOX_CENTS
    boxes_per_cycle = MONTHS_PER_FREQUENCY[frequency]

    return SubscriptionQuote(
        plan=plan,
        frequency=frequency,
        products_cents=products_cents,
        discount_cents=discount_cents,
        shipping_cents=SHIPPING_PER_BOX_CENTS,
        box_total_cents=box_total_cents,
        boxes_per_cycle=boxes_per_cycle,
        cycle_total_cents=box_total_cents * boxes_per_cycle,
        # A primeira cobrança acontece na data de início; as seguintes avançam pela periodicidade.
        next_billing_date=start_date,
    )


def cycle_amount_cents(plan: SubscriptionPlan, frequency: BillingFrequency) -> int:
    """Valor cobrado a cada ciclo: caixas do ciclo multiplicadas pelo total de cada caixa."""
    products_cents = BASE_BOX_PRICE_CENTS[plan]
    box_total_cents = products_cents - _discount_cents(products_cents, frequency) + SHIPPING_PER_BOX_CENTS
    return box_total_cents * MONTHS_PER_FREQUENCY[frequency]


def months_for(frequency: BillingFrequency) -> int:
    return MONTHS_PER_FREQUENCY[frequency]


def _discount_cents(products_cents: int, frequency: BillingFrequency) -> int:
    return products_cents * DISCOUNT_PERCENT_BY_FREQUENCY[frequency] // 100


def format_brl(cents: int) -> str:
    reais, centavos = divmod(cents, 100)
    return f"R$ {reais:,}".replace(",", ".") + f",{centavos:02d}"
