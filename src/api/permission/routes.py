from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK, HTTP_201_CREATED

from src.core.database import get_db
from src.core.dependencies import get_current_user, get_work_place_scope, require_admin, verify_csrf
from src.models import models
from src.schemas import dtos

from . import service

router = APIRouter(
  prefix="/permissions",
  tags=["permissions"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  response_model=dtos.PaginationResponse[dtos.PermissionResponse],
  status_code=HTTP_200_OK,
  summary="Listar permisos de un colaborador",
  description="Listado paginado por colaborador y año, con jornada y estado."
)
async def get_permissions(
  params: Annotated[dtos.PaginationRequest, Depends()],
  collaborator_id: int | None = Query(default=None, ge=1, description="Colaborador"),
  year: int | None = Query(default=None, ge=2000, le=2100, description="Año calendario"),
  include_historical: bool = Query(default=False, description="Incluye estados finales (historial)"),
  scope: list[int] | None = Depends(get_work_place_scope),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(
    db, collaborator_id, year, params.page, params.limit, scope, include_historical
  )


@router.get(
  "/summary/{collaborator_id}",
  response_model=dtos.PermissionSummaryResponse,
  status_code=HTTP_200_OK,
  summary="Resumen de días de un colaborador",
  description="Días usados, tope y restantes del año."
)
async def get_permission_summary(
  collaborator_id: int,
  year: int | None = Query(default=None, ge=2000, le=2100, description="Año calendario"),
  scope: list[int] | None = Depends(get_work_place_scope),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_summary(db, collaborator_id, year or date.today().year, scope)


@router.get(
  "/catalogs",
  response_model=dtos.PermissionCatalogsResponse,
  status_code=HTTP_200_OK,
  summary="Catálogos de permisos",
  description="Jornadas y estados disponibles."
)
async def get_permission_catalogs(db: AsyncSession = Depends(get_db)):
  return await service.get_catalogs(db)


@router.get(
  "/{id}",
  response_model=dtos.PermissionByIdResponse,
  status_code=HTTP_200_OK,
  summary="Obtener permiso por ID",
  description="Detalle del permiso con el colaborador asociado."
)
async def get_permission(
  id: int,
  scope: list[int] | None = Depends(get_work_place_scope),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_by_id(db, id, scope)


@router.post(
  "",
  response_model=dtos.PermissionResponse,
  status_code=HTTP_201_CREATED,
  summary="Registrar permiso",
  description="Crea la solicitud (Solicitado) con sus días/jornadas; valida tope y duplicados."
)
async def create_permission(
  data: dtos.PermissionRequest,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.create(db, data)


@router.patch(
  "/{id}/grant",
  response_model=dtos.PermissionResponse,
  status_code=HTTP_200_OK,
  summary="Conceder permiso",
  description="Solo Administrador/a: pasa de Solicitado a Concedido."
)
async def grant_permission(
  id: int,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  return await service.grant(db, id)


@router.patch(
  "/{id}/cancel",
  response_model=dtos.PermissionResponse,
  status_code=HTTP_200_OK,
  summary="Cancelar permiso",
  description="Admin, Director/a o Secretario/a; anular un concedido solo Admin."
)
async def cancel_permission(
  id: int,
  db: AsyncSession = Depends(get_db),
  user: models.User = Depends(get_current_user),
):
  return await service.cancel(db, id, user.user_role.name)
