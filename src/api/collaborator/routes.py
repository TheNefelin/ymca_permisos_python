from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from src.core.database import get_db
from src.core.dependencies import get_current_user, get_work_place_scope, require_admin, verify_csrf
from src.models import models
from src.schemas import dtos

from . import service

router = APIRouter(
  prefix="/collaborators",
  tags=["collaborators"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.CollaboratorResponse],
  status_code=HTTP_200_OK,
  summary="Listar colaboradores",
  description="Listado paginado con estatus sindical y lugares de trabajo."
)
async def get_collaborators(
  params: Annotated[dtos.PaginationRequest, Depends()],
  area_id: int | None = Query(default=None, ge=1, description="Filtra por área"),
  work_place_id: int | None = Query(default=None, ge=1, description="Filtra por lugar de trabajo"),
  scope: list[int] | None = Depends(get_work_place_scope),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(
    db, params.page, params.limit, params.search or "", area_id, work_place_id, scope
  )


@router.get(
  "/union-statuses",
  response_model=list[dtos.UnionStatusResponse],
  status_code=HTTP_200_OK,
  summary="Listar estatus sindicales",
  description="Catálogo usado por el formulario de colaboradores."
)
async def get_union_statuses(
  db: AsyncSession = Depends(get_db),
):
  return await service.get_union_statuses(db)


@router.get(
  "/import/template",
  response_model=dtos.CollaboratorImportTemplateResponse,
  status_code=HTTP_200_OK,
  summary="Plantilla CSV de importación",
  description="Columnas esperadas y una fila de ejemplo."
)
async def get_import_template():
  return dtos.CollaboratorImportTemplateResponse(content=service.import_template())


@router.post(
  "/import",
  response_model=dtos.CollaboratorImportResponse,
  status_code=HTTP_200_OK,
  summary="Importar colaboradores desde CSV",
  description=(
    "Columnas: rut, first_name, last_name, maternal_last_name, union_status, "
    "position, work_places (separados por |). Crea o actualiza por RUT."
  )
)
async def import_collaborators(
  data: dtos.CollaboratorImportRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.import_csv(db, data.content)


@router.get(
  "/{id}",
  response_model=dtos.CollaboratorResponse,
  status_code=HTTP_200_OK,
  summary="Obtener colaborador por ID"
)
async def get_collaborator(
  id: int,
  scope: list[int] | None = Depends(get_work_place_scope),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_by_id(db, id, scope)


@router.post(
  "",
  response_model=dtos.CollaboratorResponse,
  status_code=HTTP_201_CREATED,
  summary="Crear colaborador",
  description="El RUT debe ser único; el estatus y los lugares de trabajo deben existir."
)
async def create_collaborator(
  data: dtos.CollaboratorRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.create(db, data)


@router.put(
  "/{id}",
  response_model=dtos.CollaboratorResponse,
  status_code=HTTP_200_OK,
  summary="Actualizar colaborador"
)
async def update_collaborator(
  id: int,
  data: dtos.CollaboratorRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.update(db, id, data)


@router.delete(
  "/{id}",
  status_code=HTTP_204_NO_CONTENT,
  summary="Eliminar colaborador",
  description="Bloqueado si tiene un usuario vinculado o permisos registrados."
)
async def delete_collaborator(
  id: int,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  await service.delete(db, id)
