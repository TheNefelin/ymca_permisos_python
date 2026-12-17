from sqlalchemy.ext.asyncio import AsyncSession

from src.api.collaborator import service as collaborator_service
from src.schemas import dtos

from . import repository


async def get_all(
  db: AsyncSession, collaborator_id: int, year: int, page: int = 1, limit: int = 20,
  work_place_scope: list[int] | None = None,
) -> dtos.PaginationResponse[dtos.PermissionResponse]:
  # Valida existencia y alcance del colaborador (404 si no es visible).
  await collaborator_service.get_by_id(db, collaborator_id, work_place_scope)

  total = await repository.count(db, collaborator_id, year)
  entities = await repository.get_all(db, collaborator_id, year, page, limit)
  items = [dtos.PermissionResponse.model_validate(e) for e in entities]
  return dtos.PaginationResponse(page=page, limit=limit, total=total, items=items)


async def get_summary(
  db: AsyncSession, collaborator_id: int, year: int, work_place_scope: list[int] | None = None
) -> dtos.PermissionSummaryResponse:
  collaborator = await collaborator_service.get_by_id(db, collaborator_id, work_place_scope)

  used_days = float(await repository.sum_used_days(db, collaborator_id, year))
  limit_days = collaborator.union_status.days
  total = await repository.count(db, collaborator_id, year)

  return dtos.PermissionSummaryResponse(
    year=year,
    limit_days=limit_days,
    used_days=used_days,
    remaining_days=round(limit_days - used_days, 1),
    total_permissions=total,
  )
