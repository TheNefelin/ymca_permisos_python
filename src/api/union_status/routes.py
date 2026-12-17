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
  prefix="/union-statuses",
  tags=["union-statuses"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.UnionStatusResponse],
  status_code=HTTP_200_OK,
  summary="Listar estatus sindicales",
  description="Catálogo de estatus sindicales con su tope de días."
)
async def get_union_statuses(
  params: Annotated[dtos.PaginationRequest, Depends()],
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(db, params.page, params.limit, params.search or "")


@router.post(
  "",
  response_model=dtos.UnionStatusResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear estatus sindical",
  description="El nombre debe ser único."
)
async def create_union_status(
  data: dtos.UnionStatusRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.create(db, data)


@router.put(
  "/{id}",
  response_model=dtos.UnionStatusResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar estatus sindical"
)
async def update_union_status(
  id: int,
  data: dtos.UnionStatusRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.update(db, id, data)


@router.patch(
  "/{id}/enabled",
  response_model=dtos.UnionStatusResponse,
  status_code=HTTP_200_OK,
  summary="Activar o desactivar estatus sindical"
)
async def set_union_status_enabled(
  id: int,
  data: dtos.EnabledRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.set_enabled(db, id, data.is_enabled)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar estatus sindical",
  description="Bloqueado si tiene colaboradores asignados: desactívalo en su lugar."
)
async def delete_union_status(
  id: int,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  await service.delete(db, id)
