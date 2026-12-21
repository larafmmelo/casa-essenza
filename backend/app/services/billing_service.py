"""Cobrança simulada: APROVADO, FALHA e RETRY, com idempotência e limite de tentativas.

Não há integração com meio de pagamento. O "resultado" da cobrança é informado pelo
administrador (ou pelo webhook simulado), apenas para demonstrar o fluxo.
"""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.billing import ChargeAttempt, ChargeStatus
from app.models.subscription import Subscription, SubscriptionStatus
from app.services.pricing import add_months, cycle_amount_cents, months_for

MAX_ATTEMPTS_PER_PERIOD = 3
PAYMENT_REFUSED_REASON = "Pagamento recusado (simulado)."
TEMPORARY_FAILURE_REASON = "Falha temporária (simulada). Nova tentativa disponível."
ATTEMPT_LIMIT_REASON = "Limite de tentativas atingido. Cobrança encerrada como falha."


def create_charge(
    db: Session,
    subscription: Subscription,
    outcome: ChargeStatus,
    idempotency_key: str,
) -> ChargeAttempt:
    replay = _replay_if_known_key(db, subscription, outcome, idempotency_key)
    if replay is not None:
        return replay

    _ensure_chargeable(subscription)
    if _has_approved_charge(db, subscription.id, subscription.next_billing_date):
        raise ConflictError("Cobrança já aprovada para este período.")

    attempt_number = _attempts_in_period(db, subscription.id, subscription.next_billing_date) + 1
    attempt = _new_attempt(subscription, attempt_number, outcome, idempotency_key)
    db.add(attempt)
    _apply_outcome(subscription, attempt)
    return _commit(db, attempt)


def retry_charge(
    db: Session,
    subscription: Subscription,
    outcome: ChargeStatus,
    idempotency_key: str,
) -> ChargeAttempt:
    replay = _replay_if_known_key(db, subscription, outcome, idempotency_key)
    if replay is not None:
        return replay

    _ensure_chargeable(subscription)
    pending = _pending_retry(db, subscription.id, subscription.next_billing_date)
    if pending is None:
        raise ConflictError("Não há tentativa pendente para nova cobrança neste período.")

    attempts = _attempts_in_period(db, subscription.id, subscription.next_billing_date)
    if attempts >= MAX_ATTEMPTS_PER_PERIOD:
        pending.status = ChargeStatus.FALHA
        pending.failure_reason = ATTEMPT_LIMIT_REASON
        db.commit()
        raise ConflictError(ATTEMPT_LIMIT_REASON)

    # A nova tentativa substitui a pendente: a anterior é encerrada como falha, sem apagar o histórico.
    pending.status = ChargeStatus.FALHA
    pending.failure_reason = f"Encerrada pela tentativa {attempts + 1}."
    attempt = _new_attempt(subscription, attempts + 1, outcome, idempotency_key)
    db.add(attempt)
    _apply_outcome(subscription, attempt)
    return _commit(db, attempt)


def list_charges(db: Session, subscription_id: int) -> list[ChargeAttempt]:
    statement = (
        select(ChargeAttempt)
        .where(ChargeAttempt.subscription_id == subscription_id)
        .order_by(ChargeAttempt.id)
    )
    return list(db.scalars(statement))


def _replay_if_known_key(
    db: Session,
    subscription: Subscription,
    outcome: ChargeStatus,
    idempotency_key: str,
) -> ChargeAttempt | None:
    """Mesma chave e mesma requisição devolvem a tentativa já criada, sem cobrar de novo."""
    existing = db.scalar(select(ChargeAttempt).where(ChargeAttempt.idempotency_key == idempotency_key))
    if existing is None:
        return None
    if existing.subscription_id != subscription.id or _outcome_of_request(existing) != outcome:
        raise ConflictError("Esta chave de idempotência já foi usada com outra requisição.")
    return existing


def _outcome_of_request(attempt: ChargeAttempt) -> ChargeStatus:
    return attempt.requested_outcome


def _ensure_chargeable(subscription: Subscription) -> None:
    if subscription.status != SubscriptionStatus.ATIVA:
        raise ConflictError("Só é possível cobrar assinaturas ativas.")


def _has_approved_charge(db: Session, subscription_id: int, billing_date: date) -> bool:
    statement = select(ChargeAttempt.id).where(
        ChargeAttempt.subscription_id == subscription_id,
        ChargeAttempt.billing_date == billing_date,
        ChargeAttempt.status == ChargeStatus.APROVADO,
    )
    return db.scalar(statement) is not None


def _attempts_in_period(db: Session, subscription_id: int, billing_date: date) -> int:
    statement = select(func.count()).select_from(ChargeAttempt).where(
        ChargeAttempt.subscription_id == subscription_id,
        ChargeAttempt.billing_date == billing_date,
    )
    return db.scalar(statement) or 0


def _pending_retry(db: Session, subscription_id: int, billing_date: date) -> ChargeAttempt | None:
    statement = (
        select(ChargeAttempt)
        .where(
            ChargeAttempt.subscription_id == subscription_id,
            ChargeAttempt.billing_date == billing_date,
            ChargeAttempt.status == ChargeStatus.RETRY,
        )
        .order_by(ChargeAttempt.id.desc())
    )
    return db.scalars(statement).first()


def _new_attempt(
    subscription: Subscription,
    attempt_number: int,
    outcome: ChargeStatus,
    idempotency_key: str,
) -> ChargeAttempt:
    return ChargeAttempt(
        subscription_id=subscription.id,
        billing_date=subscription.next_billing_date,
        attempt_number=attempt_number,
        idempotency_key=idempotency_key,
        amount_cents=cycle_amount_cents(subscription.plan, subscription.frequency),
        status=outcome,
        requested_outcome=outcome,
        failure_reason=_reason_for(outcome),
    )


def _reason_for(outcome: ChargeStatus) -> str | None:
    if outcome == ChargeStatus.FALHA:
        return PAYMENT_REFUSED_REASON
    if outcome == ChargeStatus.RETRY:
        return TEMPORARY_FAILURE_REASON
    return None


def _apply_outcome(subscription: Subscription, attempt: ChargeAttempt) -> None:
    # Só uma cobrança aprovada avança o ciclo. Falha e retry mantêm a data de cobrança.
    if attempt.status == ChargeStatus.APROVADO:
        subscription.next_billing_date = add_months(subscription.next_billing_date, months_for(subscription.frequency))


def _commit(db: Session, attempt: ChargeAttempt) -> ChargeAttempt:
    try:
        db.commit()
    except IntegrityError as error:
        # Chave repetida ou cobrança aprovada concorrente: o banco recusou, então nada é cobrado em dobro.
        db.rollback()
        raise ConflictError("Cobrança duplicada ou chave de idempotência já utilizada.") from error
    db.refresh(attempt)
    return attempt
