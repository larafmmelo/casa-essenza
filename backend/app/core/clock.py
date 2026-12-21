from datetime import date, datetime, timezone


def today_utc() -> date:
    """Data de hoje em UTC. Centralizado para que os testes possam ajustá-la."""
    return datetime.now(timezone.utc).date()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
