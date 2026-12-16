from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_204_NO_CONTENT

from src.core.config import settings
from src.core.database import get_db
from src.core.dependencies import get_current_user, verify_csrf
from src.core.exceptions import NotFoundError
from src.core.limiter import limiter
from src.core.security import SESSION_COOKIE
from src.models import models
from src.schemas import dtos

from . import service

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(verify_csrf)])


@router.post(
  "/dev-login",
  response_model=dtos.MeResponse,
  status_code=HTTP_200_OK,
  summary="Login de desarrollo (solo DEBUG)",
  description="Login sin Google para pruebas locales: el correo debe existir en ymca_users."
)
async def dev_login(
  data: dtos.DevLoginRequest,
  response: Response,
  db: AsyncSession = Depends(get_db),
):
  if not settings.DEBUG:
    raise NotFoundError()
  return await service.login(db, data.email, response)


@router.post(
  "/google",
  response_model=dtos.MeResponse,
  status_code=HTTP_200_OK,
  summary="Iniciar sesión con Google",
  description="Canjea un access token de Google por una cookie de sesión. El correo debe existir previamente en ymca_users."
)
@limiter.limit("10/minute")
async def login_google(
  request: Request,
  data: dtos.GoogleLoginRequest,
  response: Response,
  db: AsyncSession = Depends(get_db),
):
  return await service.login_google(db, data.access_token, response)


@router.get(
  "/me",
  response_model=dtos.MeResponse,
  status_code=HTTP_200_OK,
  summary="Usuario de la sesión actual"
)
async def get_me(
  user: models.User = Depends(get_current_user),
):
  return await service.get_me(user)


@router.post(
  "/logout",
  status_code=HTTP_204_NO_CONTENT,
  summary="Cerrar sesión"
)
async def logout(
  request: Request,
  response: Response,
  db: AsyncSession = Depends(get_db),
):
  await service.logout(db, request.cookies.get(SESSION_COOKIE), response)
