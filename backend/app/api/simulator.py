from datetime import date

from fastapi import APIRouter, Query

from app.core.clock import today_utc
from app.models.subscription import BillingFrequency, SubscriptionPlan
from app.schemas.subscription import QuotePublic
from app.services.pricing import SubscriptionQuote, build_quote

router = APIRouter(prefix="/simulator", tags=["simulator"])


@router.get("/quote", response_model=QuotePublic)
def read_quote(
    plan: SubscriptionPlan,
    frequency: BillingFrequency,
    start_date: date | None = Query(default=None, description="Data da primeira cobrança. Padrão: hoje."),
) -> SubscriptionQuote:
    # Endpoint público: o cupom não depende de dados do assinante.
    return build_quote(plan, frequency, start_date or today_utc())
