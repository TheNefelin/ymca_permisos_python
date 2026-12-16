from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from src.core.database import get_db
from src.core.dependencies import require_admin, verify_csrf
from src.schemas import dtos

from . import service

router = APIRouter(
  prefix="/users",
  tags=["users"],
  dependencies=[Depends(require_admin), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.UserResponse],
  status_code=HTTP_200_OK,
  summary="Listar usuarios",
  description="Listado paginado de usuarios con su rol y colaborador."
)
async def get_users(
  params: Annotated[dtos.PaginationRequest, Depends()],
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(db, params.page, params.limit, params.search or "")


@router.post(
  "",
  response_model=dtos.UserResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear usuario",
  description="El correo debe ser único y el colaborador, si se indica, no debe tener ya un usuario."
)
async def create_user(
  data: dtos.UserCreateRequest,
  db: AsyncSession = Depends(get_db),
):
  return await service.create(db, data)


@router.get(
  "/{id}",
  response_model=dtos.UserResponse,
  status_code=HTTP_200_OK,
  summary="Obtener usuario por ID"
)
async def get_user(
  id: int,
  db: AsyncSession = Depends(get_db),
):
  return await service.get_by_id(db, id)


@router.put(
  "/{id}",
  response_model=dtos.UserResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar usuario",
  description="El correo solo se cambia si no hay identidad de Google vinculada. El cambio de rol respeta la regla del último administrador."
)
async def update_user(
  id: int,
  data: dtos.UserUpdateRequest,
  db: AsyncSession = Depends(get_db),
):
  return await service.update(db, id, data)


@router.patch(
  "/{id}/enabled",
  response_model=dtos.UserResponse,
  status_code=HTTP_200_OK,
  summary="Activar o desactivar usuario",
  description="Desactivar invalida las sesiones activas. No se puede desactivar al último administrador activo."
)
async def set_user_enabled(
  id: int,
  data: dtos.EnabledRequest,
  db: AsyncSession = Depends(get_db),
):
  return await service.set_enabled(db, id, data.is_enabled)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar usuario",
  description="Bloqueado si el usuario tiene dependencias de datos o es el último administrador activo."
)
async def delete_user(
  id: int,
  db: AsyncSession = Depends(get_db),
):
  await service.delete(db, id)
