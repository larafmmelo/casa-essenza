from datetime import date, datetime, timezone


def today_utc() -> date:
    """Data de hoje em UTC. Centralizado para que os testes possam ajustá-la."""
    return datetime.now(timezone.utc).date()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(moment: datetime) -> datetime:
    """SQLite devolve datetimes sem fuso. Os valores gravados são sempre UTC, então tratamos como UTC."""
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)
