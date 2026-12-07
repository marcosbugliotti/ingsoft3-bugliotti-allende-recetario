import time
from collections import defaultdict

from fastapi import HTTPException, status

# En memoria: el backend corre como un solo proceso (sin --workers), así que
# no hace falta Redis ni nada compartido para que esto funcione bien.
_attempts: dict[str, list[float]] = defaultdict(list)


def check_rate_limit(key: str, max_attempts: int, window_seconds: int) -> None:
    now = time.time()
    attempts = _attempts[key]
    cutoff = now - window_seconds
    while attempts and attempts[0] < cutoff:
        attempts.pop(0)

    if len(attempts) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiados intentos. Esperá un momento y volvé a intentar.",
        )

    attempts.append(now)


def reset_rate_limits() -> None:
    """Para que los tests no se pisen entre sí: cada uno arranca limpio."""
    _attempts.clear()
