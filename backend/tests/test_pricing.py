from datetime import date

from app.models.subscription import BillingFrequency as F
from app.models.subscription import SubscriptionPlan as P
from app.services.pricing import add_months, build_quote, cycle_amount_cents, format_brl


def test_monthly_wine_quote_has_no_discount() -> None:
    quote = build_quote(P.WINE, F.MONTHLY, date(2027, 1, 10))

    assert quote.products_cents == 16900
    assert quote.discount_cents == 0
    assert quote.box_total_cents == 16900 + 2990
    assert quote.boxes_per_cycle == 1
    assert quote.cycle_total_cents == quote.box_total_cents


def test_semiannual_discount_applies_to_products_only() -> None:
    quote = build_quote(P.WINE, F.SEMIANNUAL, date(2027, 1, 10))

    assert quote.discount_cents == 1690
    assert quote.box_total_cents == 16900 - 1690 + 2990
    assert quote.boxes_per_cycle == 6
    assert quote.cycle_total_cents == quote.box_total_cents * 6


def test_annual_duo_quote_uses_15_percent_discount() -> None:
    quote = build_quote(P.DUO, F.ANNUAL, date(2027, 1, 10))

    assert quote.products_cents == 24900
    assert quote.discount_cents == 3735
    assert quote.cycle_total_cents == (24900 - 3735 + 2990) * 12


def test_cycle_amount_matches_quote() -> None:
    for plan in P:
        for frequency in F:
            quote = build_quote(plan, frequency, date(2027, 1, 10))
            assert cycle_amount_cents(plan, frequency) == quote.cycle_total_cents


def test_add_months_keeps_last_day_when_month_is_shorter() -> None:
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert add_months(date(2027, 11, 15), 3) == date(2028, 2, 15)


def test_format_brl_uses_brazilian_separators() -> None:
    assert format_brl(109200) == "R$ 1.092,00"
    assert format_brl(2990) == "R$ 29,90"
