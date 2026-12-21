from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.models.billing import ChargeStatus
from app.schemas.subscription import WebhookPaymentEvent
from app.services.webhook_service import process_event, signature_is_valid

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/payments")
async def receive_payment_event(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    signature: Annotated[str | None, Header(alias="X-Webhook-Signature")] = None,
) -> dict[str, str]:
    secret = get_settings().payment_webhook_secret
    if secret is None:
        raise AppError(503, "Recebimento de webhooks não configurado.")

    # A assinatura é conferida sobre o corpo bruto, antes de qualquer interpretação do JSON.
    body = await request.body()
    if signature is None or not signature_is_valid(secret, body, signature):
        raise AppError(401, "Assinatura do webhook inválida.")

    try:
        event = WebhookPaymentEvent.model_validate_json(body)
    except ValidationError as error:
        raise AppError(422, "Evento de webhook inválido.") from error

    result = process_event(
        db,
        event_id=event.event_id,
        idempotency_key=event.idempotency_key,
        new_status=ChargeStatus(event.status),
        payload=event.model_dump(),
    )
    return {"resultado": result}
