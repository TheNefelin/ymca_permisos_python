from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_200_OK

from src.core.database import get_db
from src.core.dependencies import get_current_user, require_admin, verify_csrf
from src.models import models

from . import service

router = APIRouter(
  prefix="/export",
  tags=["export"],
  dependencies=[Depends(get_current_user), Depends(verify_csrf)],
)


@router.get(
  "",
  status_code=HTTP_200_OK,
  summary="Exportar toda la base",
  description="ZIP con un CSV por entidad del dominio."
)
async def export_all(
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  content = await service.export_all(db)
  return Response(
    content=content,
    media_type="application/zip",
    headers={"Content-Disposition": 'attachment; filename="ymca_datos.zip"'},
  )


@router.get(
  "/{entity}",
  status_code=HTTP_200_OK,
  summary="Exportar una entidad",
  description="CSV (UTF-8 con BOM) de la entidad indicada."
)
async def export_entity(
  entity: str,
  db: AsyncSession = Depends(get_db),
  _: models.User = Depends(require_admin),
):
  filename, content = await service.export_entity(db, entity)
  return Response(
    content=content.encode("utf-8-sig"),
    media_type="text/csv; charset=utf-8",
    headers={"Content-Disposition": f'attachment; filename="{filename}"'},
  )
