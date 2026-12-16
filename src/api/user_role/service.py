from sqlalchemy.ext.asyncio import AsyncSession

from src.core import audit
from src.core.exceptions import BadRequestError, ConflictError, NotFoundError
from src.core.security import ADMIN_ROLE_NAME
from src.schemas import dtos

from . import repository


async def get_all(db: AsyncSession, page: int = 1, limit: int = 20, search: str = "") -> dtos.PaginationResponse[dtos.UserRoleResponse]:
  total = await repository.count(db, search)
  entities = await repository.get_all(db, page, limit, search)
  items = [dtos.UserRoleResponse.model_validate(e) for e in entities]
  return dtos.PaginationResponse(page=page, limit=limit, total=total, items=items)


async def get_by_id(db: AsyncSession, id: int) -> dtos.UserRoleResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Rol de usuario")
  return dtos.UserRoleResponse.model_validate(entity)


async def create(db: AsyncSession, data: dtos.UserRoleRequest) -> dtos.UserRoleResponse:
  if await repository.exists_by_name(db, data.name):
    raise ConflictError(f"El rol '{data.name}' ya existe")
  entity = await repository.create(db, data.model_dump())
  await audit.record(
    db,
    action=audit.CREATE,
    entity="user_role",
    entity_id=entity.id_user_role,
    new_values={"name": entity.name, "is_enabled": entity.is_enabled},
  )
  return dtos.UserRoleResponse.model_validate(entity)


async def update(db: AsyncSession, id: int, data: dtos.UserRoleRequest) -> dtos.UserRoleResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Rol de usuario")
  if entity.name == ADMIN_ROLE_NAME and data.name != ADMIN_ROLE_NAME:
    raise BadRequestError("El rol Administrador/a no se puede renombrar")
  if await repository.exists_by_name(db, data.name, exclude_id=id):
    raise ConflictError(f"El rol '{data.name}' ya existe")

  old_values = {"name": entity.name, "is_enabled": entity.is_enabled}
  entity = await repository.update(db, entity, data.model_dump())
  new_values = {"name": entity.name, "is_enabled": entity.is_enabled}
  if old_values != new_values:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="user_role",
      entity_id=entity.id_user_role,
      old_values=old_values,
      new_values=new_values,
    )
  return dtos.UserRoleResponse.model_validate(entity)


async def set_enabled(db: AsyncSession, id: int, enabled: bool) -> dtos.UserRoleResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Rol de usuario")
  if entity.name == ADMIN_ROLE_NAME and not enabled:
    raise BadRequestError("El rol Administrador/a no se puede desactivar")

  old_enabled = entity.is_enabled
  entity = await repository.update(db, entity, {"is_enabled": enabled})
  if old_enabled != entity.is_enabled:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="user_role",
      entity_id=entity.id_user_role,
      old_values={"is_enabled": old_enabled},
      new_values={"is_enabled": entity.is_enabled},
    )
  return dtos.UserRoleResponse.model_validate(entity)


async def delete(db: AsyncSession, id: int) -> None:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Rol de usuario")
  if entity.name == ADMIN_ROLE_NAME:
    raise BadRequestError("El rol Administrador/a no se puede eliminar")
  # Regla: un rol en uso no se elimina, se desactiva.
  if await repository.count_users(db, id) > 0:
    raise ConflictError("El rol tiene usuarios asignados: desactívalo en lugar de eliminarlo")

  await audit.record(
    db,
    action=audit.DELETE,
    entity="user_role",
    entity_id=entity.id_user_role,
    old_values={"name": entity.name, "is_enabled": entity.is_enabled},
  )
  await repository.delete(db, entity)
