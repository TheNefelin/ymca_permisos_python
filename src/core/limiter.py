from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from src.core.security import SESSION_COOKIE, hash_token


def rate_limit_key(request: Request) -> str:
  """Limita por sesión si hay cookie; si no, por IP.

  Detrás de un proxy, get_remote_address usa la IP de la conexión: hay que
  declarar los proxies confiables en uvicorn o el header es falsificable.
  """
  token = request.cookies.get(SESSION_COOKIE)
  if token:
    return f"session:{hash_token(token)}"
  return get_remote_address(request)


limiter = Limiter(key_func=rate_limit_key, default_limits=["100/minute"])
