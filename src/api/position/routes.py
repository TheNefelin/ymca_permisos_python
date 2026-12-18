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
  prefix="/positions",
  tags=["positions"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.PositionResponse],
  status_code=HTTP_200_OK,
  summary="Listar cargos",
  description="Catálogo de cargos del colaborador."
)
async def get_positions(
  params: Annotated[dtos.PaginationRequest, Depends()],
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(db, params.page, params.limit, params.search or "")


@router.post(
  "",
  response_model=dtos.PositionResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear cargo",
  description="El nombre debe ser único."
)
async def create_position(
  data: dtos.PositionRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.create(db, data)


@router.put(
  "/{id}",
  response_model=dtos.PositionResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar cargo"
)
async def update_position(
  id: int,
  data: dtos.PositionRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.update(db, id, data)


@router.patch(
  "/{id}/enabled",
  response_model=dtos.PositionResponse,
  status_code=HTTP_200_OK,
  summary="Activar o desactivar cargo"
)
async def set_position_enabled(
  id: int,
  data: dtos.EnabledRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.set_enabled(db, id, data.is_enabled)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar cargo",
  description="Bloqueado si tiene colaboradores asignados: desactívalo en su lugar."
)
async def delete_position(
  id: int,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  await service.delete(db, id)
