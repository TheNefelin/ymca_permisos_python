from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.collaborator import service as collaborator_service
from src.api.user_role import service as user_role_service
from src.core import audit
from src.core.exceptions import BadRequestError, ConflictError, NotFoundError
from src.core.security import ADMIN_ROLE_NAME
from src.models import models
from src.schemas import dtos

from . import repository

# Clave fija del advisory lock que serializa las operaciones sobre administradores.
_ADMIN_LOCK_KEY = 20261215


async def get_all(db: AsyncSession, page: int = 1, limit: int = 20, search: str = "") -> dtos.PaginationResponse[dtos.UserResponse]:
  total = await repository.count(db, search)
  entities = await repository.get_all(db, page, limit, search)
  items = [dtos.UserResponse.model_validate(e) for e in entities]
  return dtos.PaginationResponse(page=page, limit=limit, total=total, items=items)


async def get_by_id(db: AsyncSession, id: int) -> dtos.UserResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Usuario")
  return dtos.UserResponse.model_validate(entity)


async def create(db: AsyncSession, data: dtos.UserCreateRequest) -> dtos.UserResponse:
  if await repository.exists_by_email(db, data.email):
    raise ConflictError(f"El correo '{data.email}' ya existe")

  await user_role_service.get_by_id(db, data.user_role_id)

  if data.collaborator_id is not None:
    await collaborator_service.get_by_id(db, data.collaborator_id)
    if await repository.get_by_collaborator_id(db, data.collaborator_id):
      raise ConflictError("Ese colaborador ya tiene un usuario asignado")

  user = await repository.create(db, {
    "email": data.email,
    "user_role_id": data.user_role_id,
    "collaborator_id": data.collaborator_id,
  })
  await audit.record(
    db,
    action=audit.CREATE,
    entity="user",
    entity_id=user.id_user,
    new_values={
      "email": user.email,
      "user_role_id": user.user_role_id,
      "is_enabled": user.is_enabled,
      "collaborator_id": user.collaborator_id,
    },
  )
  return dtos.UserResponse.model_validate(user)


async def update(db: AsyncSession, id: int, data: dtos.UserUpdateRequest) -> dtos.UserResponse:
  user = await repository.get_by_id(db, id)
  if not user:
    raise NotFoundError("Usuario")

  old_values = {"email": user.email, "user_role_id": user.user_role_id, "is_enabled": user.is_enabled}
  changes: dict = {}

  if data.email is not None and data.email != user.email:
    if user.google_sub:
      raise BadRequestError("No se puede cambiar el correo cuando ya hay una identidad de Google vinculada")
    if await repository.exists_by_email(db, data.email, exclude_id=id):
      raise ConflictError(f"El correo '{data.email}' ya existe")
    changes["email"] = data.email

  if data.user_role_id is not None and data.user_role_id != user.user_role_id:
    new_role = await user_role_service.get_by_id(db, data.user_role_id)
    if new_role.name != ADMIN_ROLE_NAME:
      await _ensure_not_last_admin(db, user)
    changes["user_role_id"] = data.user_role_id

  if not changes:
    return dtos.UserResponse.model_validate(user)

  user = await repository.update(db, user, changes)
  await audit.record(
    db,
    action=audit.UPDATE,
    entity="user",
    entity_id=user.id_user,
    old_values=old_values,
    new_values={"email": user.email, "user_role_id": user.user_role_id, "is_enabled": user.is_enabled},
  )
  return dtos.UserResponse.model_validate(user)


async def set_enabled(db: AsyncSession, id: int, enabled: bool) -> dtos.UserResponse:
  user = await repository.get_by_id(db, id)
  if not user:
    raise NotFoundError("Usuario")

  old_enabled = user.is_enabled
  if not enabled:
    await _ensure_not_last_admin(db, user)
    await repository.delete_sessions(db, user.id_user)

  user = await repository.update(db, user, {"is_enabled": enabled})
  if old_enabled != user.is_enabled:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="user",
      entity_id=user.id_user,
      old_values={"is_enabled": old_enabled},
      new_values={"is_enabled": user.is_enabled},
    )
  return dtos.UserResponse.model_validate(user)


async def delete(db: AsyncSession, id: int) -> None:
  user = await repository.get_by_id(db, id)
  if not user:
    raise NotFoundError("Usuario")

  await _ensure_not_last_admin(db, user)
  # Se audita antes del borrado: si el actor es el mismo usuario, el FK queda en NULL.
  await audit.record(
    db,
    action=audit.DELETE,
    entity="user",
    entity_id=user.id_user,
    old_values={"email": user.email, "user_role_id": user.user_role_id, "is_enabled": user.is_enabled},
  )
  # Dependencias de datos: hoy ninguna tabla referencia a ymca_users.
  # Cuando existan (permisos aprobados) se validan aquí y se bloquea el borrado.
  await repository.delete_sessions(db, user.id_user)
  await repository.delete(db, user)


async def _ensure_not_last_admin(db: AsyncSession, user: models.User) -> None:
  """Regla de oro: nunca dejar 0 administradores activos (bloquearía el sistema)."""
  if user.user_role.name != ADMIN_ROLE_NAME or not user.is_enabled:
    return
  # Lock transaccional: dos requests no pueden contar y escribir a la vez.
  await db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _ADMIN_LOCK_KEY})
  remaining = await repository.count_enabled_users_by_role(
    db, ADMIN_ROLE_NAME, exclude_user_id=user.id_user
  )
  if remaining == 0:
    raise BadRequestError("No se puede dejar el sistema sin un administrador activo")
