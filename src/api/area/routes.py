from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_admin, verify_csrf
from src.models import models
from src.schemas import dtos

from . import service

router = APIRouter(
  prefix="/areas",
  tags=["areas"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.AreaResponse],
  status_code=HTTP_200_OK,
  summary="Listar áreas",
  description="Listado paginado de áreas que agrupan los lugares de trabajo."
)
async def get_areas(
  params: Annotated[dtos.PaginationRequest, Depends()],
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(db, params.page, params.limit, params.search or "")


@router.post(
  "",
  response_model=dtos.AreaResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear área",
  description="El nombre debe ser único."
)
async def create_area(
  data: dtos.AreaRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.create(db, data)


@router.put(
  "/{id}",
  response_model=dtos.AreaResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar área"
)
async def update_area(
  id: int,
  data: dtos.AreaRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.update(db, id, data)


@router.patch(
  "/{id}/enabled",
  response_model=dtos.AreaResponse,
  status_code=HTTP_200_OK,
  summary="Activar o desactivar área"
)
async def set_area_enabled(
  id: int,
  data: dtos.EnabledRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.set_enabled(db, id, data.is_enabled)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar área",
  description="Bloqueado si tiene lugares de trabajo asignados: desactívala en su lugar."
)
async def delete_area(
  id: int,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  await service.delete(db, id)
