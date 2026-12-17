import hashlib
import secrets

from fastapi import Depends, Header, Request, Response, Security
from fastapi.security import APIKeyCookie
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core import audit
from src.core.config import settings
from src.core.database import get_db
from src.core.exceptions import ForbiddenError, UnauthorizedError
from src.models import models

SESSION_COOKIE = "ymca_session"
CSRF_COOKIE = "ymca_csrf"
ADMIN_ROLE_NAME = "Administrador/a"

# Solo para documentar la cookie en OpenAPI/Swagger; la validación real la hace get_current_user.
session_cookie = APIKeyCookie(
  name=SESSION_COOKIE,
  scheme_name="SessionCookie",
  description="Cookie HttpOnly con el token opaco de sesión.",
  auto_error=False,
)


def hash_token(token: str) -> str:
  return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_session_cookies(response: Response, token: str, csrf_token: str) -> None:
  """Sesión en cookie HttpOnly; el token CSRF sí debe ser legible por el cliente."""
  max_age = settings.SESSION_EXPIRE_MINUTES * 60
  response.set_cookie(SESSION_COOKIE, token, max_age=max_age, httponly=True,
                      secure=settings.COOKIE_SECURE, samesite="lax", path="/")
  response.set_cookie(CSRF_COOKIE, csrf_token, max_age=max_age, httponly=False,
                      secure=settings.COOKIE_SECURE, samesite="lax", path="/")


def clear_session_cookies(response: Response) -> None:
  response.delete_cookie(SESSION_COOKIE, path="/")
  response.delete_cookie(CSRF_COOKIE, path="/")


async def get_current_user(
  request: Request,
  db: AsyncSession = Depends(get_db),
  _cookie: str | None = Security(session_cookie),
) -> models.User:
  """Excepción documentada a la regla de capas: core puede leer el ORM del usuario y su rol."""
  token = request.cookies.get(SESSION_COOKIE)
  if not token:
    raise UnauthorizedError("Falta la cookie de sesión")

  stmt = (
    select(models.User)
    .join(models.Session, models.Session.user_id == models.User.id_user)
    .join(models.UserRole, models.User.user_role_id == models.UserRole.id_user_role)
    .options(selectinload(models.User.user_role))
    .where(
      models.Session.token_hash == hash_token(token),
      models.Session.expires_at > func.now(),
      models.User.is_enabled,
      models.UserRole.is_enabled,
    )
  )
  user = (await db.execute(stmt)).scalar_one_or_none()
  if not user:
    raise UnauthorizedError("Sesión inválida o expirada")
  return user


async def require_admin(user: models.User = Depends(get_current_user)) -> models.User:
  if user.user_role.name != ADMIN_ROLE_NAME:
    raise ForbiddenError("Se requiere el rol Administrador/a")
  audit.set_actor(user)
  return user


async def get_work_place_scope(
  user: models.User = Depends(get_current_user),
  db: AsyncSession = Depends(get_db),
) -> list[int] | None:
  """Lugares de trabajo visibles para el usuario.

  `None` = sin restricción (Administrador/a). Una lista (posiblemente vacía)
  = solo colaboradores asociados a esos lugares.
  """
  if user.user_role.name == ADMIN_ROLE_NAME:
    return None
  if user.collaborator_id is None:
    return []

  stmt = select(models.CollaboratorWorkPlace.work_place_id).where(
    models.CollaboratorWorkPlace.collaborator_id == user.collaborator_id
  )
  return list((await db.execute(stmt)).scalars().all())


async def verify_csrf(request: Request, x_csrf_token: str | None = Header(default=None)) -> None:
  """Doble envío: cookie legible vs header. Solo exige si ya existe la cookie CSRF."""
  if request.method in ("GET", "HEAD", "OPTIONS"):
    return
  cookie = request.cookies.get(CSRF_COOKIE)
  if cookie is None:
    return
  if not x_csrf_token or not secrets.compare_digest(cookie, x_csrf_token):
    raise ForbiddenError("El token CSRF no coincide")
