from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_admin, verify_csrf
from src.models import models
from src.schemas import dtos

from . import service

router = APIRouter(
  prefix="/work-places",
  tags=["work-places"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.WorkPlaceResponse],
  status_code=HTTP_200_OK,
  summary="Listar lugares de trabajo",
  description="Listado paginado de lugares de trabajo, con su área. Filtra por área y busca por nombre o dirección."
)
async def get_work_places(
  params: Annotated[dtos.PaginationRequest, Depends()],
  area_id: int | None = Query(default=None, ge=1, description="Filtra por área"),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(db, params.page, params.limit, params.search or "", area_id)


@router.post(
  "",
  response_model=dtos.WorkPlaceResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear lugar de trabajo",
  description="El nombre debe ser único y el área debe existir."
)
async def create_work_place(
  data: dtos.WorkPlaceRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.create(db, data)


@router.put(
  "/{id}",
  response_model=dtos.WorkPlaceResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar lugar de trabajo"
)
async def update_work_place(
  id: int,
  data: dtos.WorkPlaceRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.update(db, id, data)


@router.patch(
  "/{id}/enabled",
  response_model=dtos.WorkPlaceResponse,
  status_code=HTTP_200_OK,
  summary="Activar o desactivar lugar de trabajo"
)
async def set_work_place_enabled(
  id: int,
  data: dtos.EnabledRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.set_enabled(db, id, data.is_enabled)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar lugar de trabajo",
  description="Bloqueado si tiene colaboradores asignados: desactívalo en su lugar."
)
async def delete_work_place(
  id: int,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  await service.delete(db, id)
