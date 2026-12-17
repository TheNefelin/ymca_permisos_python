from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK

from src.core.database import get_db
from src.core.dependencies import get_current_user, get_work_place_scope, verify_csrf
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
  collaborator_id: int = Query(ge=1, description="Colaborador"),
  year: int | None = Query(default=None, ge=2000, le=2100, description="Año calendario"),
  scope: list[int] | None = Depends(get_work_place_scope),
  db: AsyncSession = Depends(get_db),
):
  return await service.get_all(
    db, collaborator_id, year or date.today().year, params.page, params.limit, scope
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
