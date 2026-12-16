import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from src.core.config import settings
from src.core.exceptions import UnauthorizedError, UpstreamError

TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


@dataclass(frozen=True)
class GoogleIdentity:
  email: str
  sub: str
  picture: str | None = None


def _fetch_tokeninfo(access_token: str) -> dict:
  query = urllib.parse.urlencode({"access_token": access_token})
  with urllib.request.urlopen(f"{TOKENINFO_URL}?{query}", timeout=5) as response:
    return json.loads(response.read().decode("utf-8"))


def _fetch_userinfo(access_token: str) -> dict:
  request = urllib.request.Request(USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
  with urllib.request.urlopen(request, timeout=5) as response:
    return json.loads(response.read().decode("utf-8"))


async def verify_access_token(access_token: str) -> GoogleIdentity:
  """Valida el access_token de Google (flujo GIS implícito) contra tokeninfo.

  Google valida la firma y los claims del lado del servidor. Se exige
  aud == GOOGLE_CLIENT_ID (un token de otra app no debe dar acceso) y
  email_verified. Se usa urllib de la stdlib en un hilo en vez de httpx para
  no sumar una dependencia por una sola llamada GET.
  """
  try:
    data = await asyncio.to_thread(_fetch_tokeninfo, access_token)
  except urllib.error.HTTPError as exc:
    if exc.code in (400, 401, 403):
      raise UnauthorizedError("Token de Google inválido")
    raise UpstreamError("Google rechazó la validación del token")
  except (urllib.error.URLError, TimeoutError, OSError):
    raise UpstreamError("No se pudo contactar a Google para validar el token")

  if not settings.GOOGLE_CLIENT_ID or data.get("aud") != settings.GOOGLE_CLIENT_ID:
    raise UnauthorizedError("El Client ID de Google no coincide")
  if str(data.get("email_verified", "")).lower() != "true":
    raise UnauthorizedError("El correo de Google no está verificado")

  email = (data.get("email") or "").strip().lower()
  sub = data.get("sub") or ""
  if not email or not sub:
    raise UnauthorizedError("El token de Google no trae email o sub")

  # Degradación suave: sin foto el login sigue (el front muestra placeholder).
  picture = await _fetch_picture(access_token)
  return GoogleIdentity(email=email, sub=sub, picture=picture)


async def _fetch_picture(access_token: str) -> str | None:
  try:
    info = await asyncio.to_thread(_fetch_userinfo, access_token)
  except (urllib.error.URLError, TimeoutError, OSError):
    return None
  picture = info.get("picture")
  return picture if isinstance(picture, str) else None
