from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models import models


def _year_filters(collaborator_id: int, year: int):
  return (
    models.Permission.collaborator_id == collaborator_id,
    models.Permission.permission_date >= date(year, 1, 1),
    models.Permission.permission_date < date(year + 1, 1, 1),
  )


async def count(db: AsyncSession, collaborator_id: int, year: int) -> int:
  stmt = select(func.count(models.Permission.id_permission)).where(
    *_year_filters(collaborator_id, year)
  )
  return (await db.execute(stmt)).scalar_one()


async def get_all(
  db: AsyncSession, collaborator_id: int, year: int, page: int = 1, limit: int = 20
) -> list[models.Permission]:
  stmt = (
    select(models.Permission)
    .options(
      selectinload(models.Permission.permission_period),
      selectinload(models.Permission.permission_status),
    )
    .where(*_year_filters(collaborator_id, year))
    .order_by(models.Permission.permission_date.desc(), models.Permission.id_permission.desc())
    .offset((page - 1) * limit)
    .limit(limit)
  )
  return list((await db.execute(stmt)).scalars().all())


async def sum_used_days(db: AsyncSession, collaborator_id: int, year: int) -> Decimal:
  """Suma la fracción de día solo de los estados que descuentan cupo."""
  stmt = (
    select(func.coalesce(func.sum(models.PermissionPeriod.value), 0))
    .select_from(models.Permission)
    .join(
      models.PermissionPeriod,
      models.Permission.permission_period_id == models.PermissionPeriod.id_permission_period,
    )
    .join(
      models.PermissionStatus,
      models.Permission.permission_status_id == models.PermissionStatus.id_permission_status,
    )
    .where(*_year_filters(collaborator_id, year), models.PermissionStatus.counts_toward_limit)
  )
  return (await db.execute(stmt)).scalar_one()
