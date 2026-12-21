import hashlib
import hmac

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.billing import ChargeAttempt, ChargeStatus, WebhookEvent
from app.models.subscription import Subscription
from app.services.pricing import add_months, months_for
from app.services.billing_service import PAYMENT_REFUSED_REASON

WEBHOOK_EVENT_TYPE = "charge.updated"
DUPLICATE = "duplicado"
PROCESSED = "processado"
IGNORED = "ignorado"


def sign_payload(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def signature_is_valid(secret: str, body: bytes, signature: str) -> bool:
    # compare_digest evita diferenças de tempo que revelariam a assinatura correta.
    return hmac.compare_digest(sign_payload(secret, body), signature)


def process_event(
    db: Session,
    event_id: str,
    idempotency_key: str,
    new_status: ChargeStatus,
    payload: dict,
) -> str:
    """Registra o evento e aplica o resultado à cobrança pendente, uma única vez por event_id."""
    if db.scalar(select(WebhookEvent.id).where(WebhookEvent.event_id == event_id)) is not None:
        return DUPLICATE

    event = WebhookEvent(event_id=event_id, event_type=WEBHOOK_EVENT_TYPE, payload=payload, processed=False)
    db.add(event)

    attempt = db.scalar(select(ChargeAttempt).where(ChargeAttempt.idempotency_key == idempotency_key))
    if attempt is None or attempt.status != ChargeStatus.RETRY:
        event.note = "Evento sem efeito: cobrança não encontrada ou já encerrada."
        db.commit()
        return IGNORED

    attempt.status = new_status
    attempt.failure_reason = PAYMENT_REFUSED_REASON if new_status == ChargeStatus.FALHA else None
    if new_status == ChargeStatus.APROVADO:
        _advance_cycle(db, attempt)

    event.processed = True
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise ConflictError("Este evento não pode ser aplicado: o período já foi cobrado.") from error
    return PROCESSED


def _advance_cycle(db: Session, attempt: ChargeAttempt) -> None:
    subscription = db.get(Subscription, attempt.subscription_id)
    # Só avança se a cobrança aprovada for a do período atual da assinatura.
    if subscription is not None and subscription.next_billing_date == attempt.billing_date:
        subscription.next_billing_date = add_months(subscription.next_billing_date, months_for(subscription.frequency))
