from contextvars import ContextVar
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logger import get_request_id
from src.models import models

CREATE = "CREATE"
UPDATE = "UPDATE"
DELETE = "DELETE"

# Actor de la request actual; lo setea require_admin y lo leen los servicios.
_actor: ContextVar[models.User | None] = ContextVar("audit_actor", default=None)


def set_actor(user: models.User | None) -> None:
  _actor.set(user)


def get_actor() -> models.User | None:
  return _actor.get()


def _jsonable(value: Any) -> Any:
  if isinstance(value, dict):
    return {key: _jsonable(item) for key, item in value.items()}
  if isinstance(value, (list, tuple)):
    return [_jsonable(item) for item in value]
  if isinstance(value, (datetime, date)):
    return value.isoformat()
  if isinstance(value, Decimal):
    return float(value)
  return value


async def record(
  db: AsyncSession,
  *,
  action: str,
  entity: str,
  entity_id: int | None,
  old_values: dict | None = None,
  new_values: dict | None = None,
) -> models.AuditLog:
  """Registra un cambio de negocio en la misma transacción que la operación."""
  actor = _actor.get()
  entry = models.AuditLog(
    user_id=actor.id_user if actor else None,
    actor_email=actor.email if actor else None,
    action=action,
    entity=entity,
    entity_id=entity_id,
    old_values=_jsonable(old_values) if old_values is not None else None,
    new_values=_jsonable(new_values) if new_values is not None else None,
    request_id=get_request_id() or None,
  )
  db.add(entry)
  await db.flush()
  return entry
