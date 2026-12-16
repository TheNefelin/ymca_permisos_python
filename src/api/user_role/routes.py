from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from src.core.database import get_db
from src.core.dependencies import require_admin, verify_csrf
from src.schemas import dtos

from . import service

router = APIRouter(
  prefix="/user-roles",
  tags=["user-roles"],
  dependencies=[Depends(require_admin), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.UserRoleResponse],
  status_code=HTTP_200_OK,
  summary="Listar roles de usuario",
  description="Listado paginado de roles de usuario."
)
async def get_user_roles(
  params: Annotated[dtos.PaginationRequest, Depends()],
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(db, params.page, params.limit, params.search or "")


@router.get(
  "/{id}",
  response_model=dtos.UserRoleResponse,
  status_code=HTTP_200_OK,
  summary="Obtener rol de usuario por ID"
)
async def get_user_role(
  id: int,
  db: AsyncSession = Depends(get_db),
):
  return await service.get_by_id(db, id)


@router.post(
  "",
  response_model=dtos.UserRoleResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear rol de usuario"
)
async def create_user_role(
  data: dtos.UserRoleRequest,
  db: AsyncSession = Depends(get_db),
):
  return await service.create(db, data)


@router.put(
  "/{id}",
  response_model=dtos.UserRoleResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar rol de usuario"
)
async def update_user_role(
  id: int,
  data: dtos.UserRoleRequest,
  db: AsyncSession = Depends(get_db),
):
  return await service.update(db, id, data)


@router.patch(
  "/{id}/enabled",
  response_model=dtos.UserRoleResponse,
  status_code=HTTP_200_OK,
  summary="Activar o desactivar rol de usuario"
)
async def set_user_role_enabled(
  id: int,
  data: dtos.EnabledRequest,
  db: AsyncSession = Depends(get_db),
):
  return await service.set_enabled(db, id, data.is_enabled)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar rol de usuario",
  description="Bloqueado si el rol tiene usuarios asignados: desactívalo en su lugar."
)
async def delete_user_role(
  id: int,
  db: AsyncSession = Depends(get_db),
):
  await service.delete(db, id)
