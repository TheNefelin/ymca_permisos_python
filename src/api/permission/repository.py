from datetime import date
from decimal import Decimal

from sqlalchemy import extract, func, select, tuple_
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.exceptions import BadRequestError, ConflictError
from src.models import models


def _year_filter(year: int | None):
  """La solicitud entra si tiene al menos un detalle en ese año (sin año, no filtra)."""
  if year is None:
    return None
  return models.Permission.details.any(
    extract("year", models.PermissionDetail.permission_date) == year
  )


def _list_filters(
  collaborator_id: int | None, year: int | None, include_historical: bool,
  work_place_scope: list[int] | None, only_requested: bool,
) -> list:
  filters = []
  if collaborator_id is not None:
    filters.append(models.Permission.collaborator_id == collaborator_id)
  year_filter = _year_filter(year)
  if year_filter is not None:
    filters.append(year_filter)
  if work_place_scope is not None:
    filters.append(
      models.Permission.collaborator.has(
        models.Collaborator.work_places.any(
          models.WorkPlace.id_work_place.in_(work_place_scope)
        )
      )
    )
  if not include_historical:
    filters.append(
      models.Permission.permission_status.has(models.PermissionStatus.is_operational.is_(True))
    )
  if only_requested:
    filters.append(
      models.Permission.permission_status.has(
        models.PermissionStatus.counts_toward_limit.is_(False)
      )
    )
  return filters


async def count(
  db: AsyncSession, collaborator_id: int | None, year: int | None,
  include_historical: bool = False, work_place_scope: list[int] | None = None,
  only_requested: bool = False,
) -> int:
  stmt = select(func.count(models.Permission.id_permission)).where(
    *_list_filters(collaborator_id, year, include_historical, work_place_scope, only_requested)
  )
  return (await db.execute(stmt)).scalar_one()


async def get_all(
  db: AsyncSession, collaborator_id: int | None, year: int | None, page: int = 1, limit: int = 20,
  include_historical: bool = False, work_place_scope: list[int] | None = None,
  only_requested: bool = False,
) -> list[models.Permission]:
  stmt = (
    select(models.Permission)
    .options(
      selectinload(models.Permission.collaborator),
      selectinload(models.Permission.permission_status),
      selectinload(models.Permission.details).selectinload(models.PermissionDetail.permission_period),
    )
    .where(*_list_filters(collaborator_id, year, include_historical, work_place_scope, only_requested))
    .order_by(models.Permission.created_at.desc(), models.Permission.id_permission.desc())
    .offset((page - 1) * limit)
    .limit(limit)
  )
  return list((await db.execute(stmt)).scalars().all())


async def sum_used_days(db: AsyncSession, collaborator_id: int, year: int) -> Decimal:
  """Suma la fracción de día solo de los estados que descuentan cupo."""
  stmt = (
    select(func.coalesce(func.sum(models.PermissionPeriod.value), 0))
    .select_from(models.PermissionDetail)
    .join(
      models.Permission,
      models.Permission.id_permission == models.PermissionDetail.permission_id,
    )
    .join(
      models.PermissionPeriod,
      models.PermissionDetail.permission_period_id == models.PermissionPeriod.id_permission_period,
    )
    .join(
      models.PermissionStatus,
      models.Permission.permission_status_id == models.PermissionStatus.id_permission_status,
    )
    .where(
      models.PermissionDetail.collaborator_id == collaborator_id,
      extract("year", models.PermissionDetail.permission_date) == year,
      models.PermissionStatus.counts_toward_limit,
    )
  )
  return (await db.execute(stmt)).scalar_one()


async def sum_active_days_by_date(
  db: AsyncSession, collaborator_id: int, dates: list[date]
) -> dict[date, Decimal]:
  """Días ya ocupados por fecha (todas las solicitudes activas, sin importar el estado final)."""
  if not dates:
    return {}
  stmt = (
    select(
      models.PermissionDetail.permission_date,
      func.coalesce(func.sum(models.PermissionPeriod.value), 0),
    )
    .select_from(models.PermissionDetail)
    .join(
      models.Permission,
      models.Permission.id_permission == models.PermissionDetail.permission_id,
    )
    .join(
      models.PermissionPeriod,
      models.PermissionDetail.permission_period_id == models.PermissionPeriod.id_permission_period,
    )
    .join(
      models.PermissionStatus,
      models.Permission.permission_status_id == models.PermissionStatus.id_permission_status,
    )
    .where(
      models.PermissionDetail.collaborator_id == collaborator_id,
      models.PermissionDetail.permission_date.in_(dates),
      models.PermissionStatus.is_operational.is_(True),
    )
    .group_by(models.PermissionDetail.permission_date)
  )
  return {row[0]: row[1] for row in (await db.execute(stmt)).all()}


async def sum_pending_days(db: AsyncSession, collaborator_id: int, year: int) -> Decimal:
  """Días de solicitudes abiertas (Solicitado), que aún no consumen cupo."""
  stmt = (
    select(func.coalesce(func.sum(models.PermissionPeriod.value), 0))
    .select_from(models.PermissionDetail)
    .join(
      models.Permission,
      models.Permission.id_permission == models.PermissionDetail.permission_id,
    )
    .join(
      models.PermissionPeriod,
      models.PermissionDetail.permission_period_id == models.PermissionPeriod.id_permission_period,
    )
    .join(
      models.PermissionStatus,
      models.Permission.permission_status_id == models.PermissionStatus.id_permission_status,
    )
    .where(
      models.PermissionDetail.collaborator_id == collaborator_id,
      extract("year", models.PermissionDetail.permission_date) == year,
      models.PermissionStatus.is_operational.is_(True),
      models.PermissionStatus.counts_toward_limit.is_(False),
    )
  )
  return (await db.execute(stmt)).scalar_one()


async def get_by_id(db: AsyncSession, id: int) -> models.Permission | None:
  stmt = (
    select(models.Permission)
    .options(
      selectinload(models.Permission.collaborator),
      selectinload(models.Permission.permission_status),
      selectinload(models.Permission.details).selectinload(models.PermissionDetail.permission_period),
    )
    .where(models.Permission.id_permission == id)
  )
  return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_id_with_collaborator(db: AsyncSession, id: int) -> models.Permission | None:
  stmt = (
    select(models.Permission)
    .options(
      selectinload(models.Permission.permission_status),
      selectinload(models.Permission.details).selectinload(models.PermissionDetail.permission_period),
      selectinload(models.Permission.collaborator).selectinload(models.Collaborator.union_status),
      selectinload(models.Permission.collaborator).selectinload(models.Collaborator.work_places)
        .selectinload(models.WorkPlace.area),
    )
    .where(models.Permission.id_permission == id)
  )
  return (await db.execute(stmt)).scalar_one_or_none()


async def get_periods(db: AsyncSession) -> list[models.PermissionPeriod]:
  return list(
    (await db.execute(select(models.PermissionPeriod).order_by(models.PermissionPeriod.id_permission_period)))
    .scalars().all()
  )


async def get_periods_by_ids(db: AsyncSession, ids: list[int]) -> list[models.PermissionPeriod]:
  if not ids:
    return []
  return list(
    (await db.execute(select(models.PermissionPeriod).where(models.PermissionPeriod.id_permission_period.in_(ids))))
    .scalars().all()
  )


async def get_statuses(db: AsyncSession) -> list[models.PermissionStatus]:
  return list(
    (await db.execute(select(models.PermissionStatus).order_by(models.PermissionStatus.id_permission_status)))
    .scalars().all()
  )


async def get_status_by_name(db: AsyncSession, name: str) -> models.PermissionStatus | None:
  stmt = select(models.PermissionStatus).where(models.PermissionStatus.name == name)
  return (await db.execute(stmt)).scalar_one_or_none()


async def find_overlapping_days(
  db: AsyncSession, collaborator_id: int, pairs: list[tuple[date, int]]
) -> list[tuple[date, int]]:
  if not pairs:
    return []
  stmt = (
    select(models.PermissionDetail.permission_date, models.PermissionDetail.permission_period_id)
    .join(
      models.Permission,
      models.Permission.id_permission == models.PermissionDetail.permission_id,
    )
    .join(
      models.PermissionStatus,
      models.Permission.permission_status_id == models.PermissionStatus.id_permission_status,
    )
    .where(
      models.PermissionDetail.collaborator_id == collaborator_id,
      tuple_(models.PermissionDetail.permission_date, models.PermissionDetail.permission_period_id).in_(pairs),
      # Un permiso cerrado (Cancelado) no bloquea la misma fecha de nuevo.
      models.PermissionStatus.is_operational.is_(True),
    )
  )
  return [(row[0], row[1]) for row in (await db.execute(stmt)).all()]


async def create(
  db: AsyncSession, collaborator_id: int, status_id: int, reason: str | None,
  details: list[dict],
) -> models.Permission:
  entity = models.Permission(
    collaborator_id=collaborator_id, permission_status_id=status_id, reason=reason
  )
  db.add(entity)
  await db.flush()

  db.add_all([
    models.PermissionDetail(
      permission_id=entity.id_permission,
      collaborator_id=collaborator_id,
      permission_date=detail["permission_date"],
      permission_period_id=detail["permission_period_id"],
    )
    for detail in details
  ])
  try:
    await db.flush()
  except DBAPIError as error:
    _translate_db_error(error)
  return await get_by_id(db, entity.id_permission)


async def update(db: AsyncSession, entity: models.Permission, data: dict) -> models.Permission:
  for key, value in data.items():
    setattr(entity, key, value)
  try:
    await db.flush()
  except DBAPIError as error:
    _translate_db_error(error)
  # El estado cambió: la relación ya cargada conserva el objeto viejo.
  db.expire(entity, ["permission_status"])
  return await get_by_id(db, entity.id_permission)


def _translate_db_error(error: DBAPIError) -> None:
  """Convierte las excepciones de los triggers de la BD en errores de negocio."""
  message = str(error.orig)
  if "Ya existe un permiso activo" in message:
    raise ConflictError("Ya existe un permiso activo para esa fecha y jornada") from error
  if "Límite de días de permiso excedido" in message:
    raise BadRequestError("Se excede el tope anual de días de permiso") from error
  raise error
