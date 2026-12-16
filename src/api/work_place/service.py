from sqlalchemy.ext.asyncio import AsyncSession

from src.core import audit
from src.core.exceptions import ConflictError, NotFoundError
from src.models import models
from src.schemas import dtos

from . import repository


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = "", area_id: int | None = None
) -> dtos.PaginationResponse[dtos.WorkPlaceResponse]:
  total = await repository.count(db, search, area_id)
  entities = await repository.get_all(db, page, limit, search, area_id)
  items = [dtos.WorkPlaceResponse.model_validate(e) for e in entities]
  return dtos.PaginationResponse(page=page, limit=limit, total=total, items=items)


async def create(db: AsyncSession, data: dtos.WorkPlaceRequest) -> dtos.WorkPlaceResponse:
  if not await repository.get_area_by_id(db, data.area_id):
    raise NotFoundError("Área")
  if await repository.exists_by_name(db, data.name):
    raise ConflictError(f"El lugar de trabajo '{data.name}' ya existe")
  if data.code and await repository.exists_by_code(db, data.code):
    raise ConflictError(f"El código '{data.code}' ya existe")

  entity = await repository.create(db, data.model_dump())
  await audit.record(
    db,
    action=audit.CREATE,
    entity="work_place",
    entity_id=entity.id_work_place,
    new_values=_snapshot(entity),
  )
  return dtos.WorkPlaceResponse.model_validate(entity)


async def update(db: AsyncSession, id: int, data: dtos.WorkPlaceRequest) -> dtos.WorkPlaceResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Lugar de trabajo")
  if not await repository.get_area_by_id(db, data.area_id):
    raise NotFoundError("Área")
  if await repository.exists_by_name(db, data.name, exclude_id=id):
    raise ConflictError(f"El lugar de trabajo '{data.name}' ya existe")
  if data.code and await repository.exists_by_code(db, data.code, exclude_id=id):
    raise ConflictError(f"El código '{data.code}' ya existe")

  old_values = _snapshot(entity)
  entity = await repository.update(db, entity, data.model_dump())
  new_values = _snapshot(entity)
  if old_values != new_values:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="work_place",
      entity_id=entity.id_work_place,
      old_values=old_values,
      new_values=new_values,
    )
  return dtos.WorkPlaceResponse.model_validate(entity)


async def set_enabled(db: AsyncSession, id: int, enabled: bool) -> dtos.WorkPlaceResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Lugar de trabajo")

  old_enabled = entity.is_enabled
  entity = await repository.update(db, entity, {"is_enabled": enabled})
  if old_enabled != entity.is_enabled:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="work_place",
      entity_id=entity.id_work_place,
      old_values={"is_enabled": old_enabled},
      new_values={"is_enabled": entity.is_enabled},
    )
  return dtos.WorkPlaceResponse.model_validate(entity)


async def delete(db: AsyncSession, id: int) -> None:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Lugar de trabajo")
  # Regla: un lugar en uso no se elimina, se desactiva.
  if await repository.count_collaborators(db, id) > 0:
    raise ConflictError("El lugar de trabajo tiene colaboradores asignados: desactívalo en lugar de eliminarlo")

  await audit.record(
    db,
    action=audit.DELETE,
    entity="work_place",
    entity_id=entity.id_work_place,
    old_values=_snapshot(entity),
  )
  await repository.delete(db, entity)


def _snapshot(entity: models.WorkPlace) -> dict:
  return {
    "area_id": entity.area_id,
    "name": entity.name,
    "code": entity.code,
    "address": entity.address,
    "is_enabled": entity.is_enabled,
  }
