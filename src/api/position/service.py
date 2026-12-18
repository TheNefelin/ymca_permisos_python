from sqlalchemy.ext.asyncio import AsyncSession

from src.core import audit
from src.core.exceptions import ConflictError, NotFoundError
from src.schemas import dtos

from . import repository


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = ""
) -> dtos.PaginationResponse[dtos.PositionResponse]:
  total = await repository.count(db, search)
  entities = await repository.get_all(db, page, limit, search)
  items = [dtos.PositionResponse.model_validate(e) for e in entities]
  return dtos.PaginationResponse(page=page, limit=limit, total=total, items=items)


async def create(db: AsyncSession, data: dtos.PositionRequest) -> dtos.PositionResponse:
  if await repository.exists_by_name(db, data.name):
    raise ConflictError(f"El cargo '{data.name}' ya existe")

  entity = await repository.create(db, data.model_dump())
  await audit.record(
    db,
    action=audit.CREATE,
    entity="position",
    entity_id=entity.id_position,
    new_values={"name": entity.name, "is_enabled": entity.is_enabled},
  )
  return dtos.PositionResponse.model_validate(entity)


async def update(db: AsyncSession, id: int, data: dtos.PositionRequest) -> dtos.PositionResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Cargo")
  if await repository.exists_by_name(db, data.name, exclude_id=id):
    raise ConflictError(f"El cargo '{data.name}' ya existe")

  old_values = {"name": entity.name, "is_enabled": entity.is_enabled}
  entity = await repository.update(db, entity, data.model_dump())
  new_values = {"name": entity.name, "is_enabled": entity.is_enabled}
  if old_values != new_values:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="position",
      entity_id=entity.id_position,
      old_values=old_values,
      new_values=new_values,
    )
  return dtos.PositionResponse.model_validate(entity)


async def set_enabled(db: AsyncSession, id: int, enabled: bool) -> dtos.PositionResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Cargo")

  old_enabled = entity.is_enabled
  entity = await repository.update(db, entity, {"is_enabled": enabled})
  if old_enabled != entity.is_enabled:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="position",
      entity_id=entity.id_position,
      old_values={"is_enabled": old_enabled},
      new_values={"is_enabled": entity.is_enabled},
    )
  return dtos.PositionResponse.model_validate(entity)


async def delete(db: AsyncSession, id: int) -> None:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Cargo")
  # Regla: un cargo en uso no se elimina, se desactiva.
  if await repository.count_collaborators(db, id) > 0:
    raise ConflictError("El cargo tiene colaboradores asignados: desactívalo en lugar de eliminarlo")

  await audit.record(
    db,
    action=audit.DELETE,
    entity="position",
    entity_id=id,
    old_values={"name": entity.name, "is_enabled": entity.is_enabled},
  )
  await repository.delete(db, entity)
