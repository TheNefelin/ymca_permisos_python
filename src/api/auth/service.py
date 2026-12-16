import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import security
from src.core.config import settings
from src.core.exceptions import UnauthorizedError
from src.models import models
from src.schemas import dtos

from . import google_service, repository


async def login_google(db: AsyncSession, access_token: str, response: Response) -> dtos.MeResponse:
  identity = await google_service.verify_access_token(access_token)
  return await login(db, identity.email, response, google_sub=identity.sub, picture=identity.picture)


async def login(db: AsyncSession, email: str, response: Response, google_sub: str | None = None, picture: str | None = None) -> dtos.MeResponse:
  """Login solo para correos ya registrados en ymca_users (sin auto-registro)."""
  user = await repository.get_user_by_email(db, email)
  if not user or not user.is_enabled:
    raise UnauthorizedError("El correo no está registrado o no está autorizado")

  # Completa/refresca datos del usuario existente (google_sub la primera vez;
  # la foto se refresca porque Google es la fuente vigente de la imagen).
  changes: dict = {}
  if google_sub and not user.google_sub:
    changes["google_sub"] = google_sub
  if picture and picture != user.picture_url:
    changes["picture_url"] = picture
  if changes:
    user = await repository.update_user(db, user, changes)

  token = secrets.token_urlsafe(32)
  csrf_token = secrets.token_urlsafe(32)
  expires_at = datetime.now(tz=timezone.utc) + timedelta(minutes=settings.SESSION_EXPIRE_MINUTES)
  await repository.delete_expired_sessions(db, user.id_user)
  await repository.create_session(db, user.id_user, security.hash_token(token), expires_at)
  security.issue_session_cookies(response, token, csrf_token)
  return dtos.MeResponse.model_validate(user)


async def get_me(user: models.User) -> dtos.MeResponse:
  return dtos.MeResponse.model_validate(user)


async def logout(db: AsyncSession, token: str | None, response: Response) -> None:
  if token:
    session = await repository.get_session_by_hash(db, security.hash_token(token))
    if session:
      await repository.delete_session(db, session)
  security.clear_session_cookies(response)
