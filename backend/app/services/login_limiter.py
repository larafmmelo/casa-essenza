"""Limite de tentativas de login por e-mail.

Após MAX_FAILURES senhas erradas dentro de WINDOW, novas tentativas recebem 429 até a janela passar.
O estado fica na memória do processo: funciona para uma instância da API, mas não é compartilhado
entre várias réplicas. Para isso, o contador precisaria ir para um armazenamento comum (ex.: Redis).
"""

import threading
from collections import defaultdict, deque
from datetime import datetime, timedelta

from app.core.exceptions import AppError

MAX_FAILURES = 5
WINDOW = timedelta(minutes=15)


class LoginLimiter:
    def __init__(self) -> None:
        self._failures: defaultdict[str, deque[datetime]] = defaultdict(deque)
        self._lock = threading.Lock()

    def ensure_allowed(self, key: str, now: datetime) -> None:
        with self._lock:
            if len(self._recent_failures(key, now)) >= MAX_FAILURES:
                raise AppError(429, "Muitas tentativas de login. Aguarde alguns minutos e tente novamente.")

    def record_failure(self, key: str, now: datetime) -> None:
        with self._lock:
            self._recent_failures(key, now).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()

    def _recent_failures(self, key: str, now: datetime) -> deque[datetime]:
        # Descarta falhas fora da janela antes de contar. Chamado sempre com o lock já adquirido.
        failures = self._failures[key]
        while failures and now - failures[0] > WINDOW:
            failures.popleft()
        return failures


login_limiter = LoginLimiter()
