from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models import models


def _search_filter(search: str):
  pattern = f"%{search}%"
  return models.WorkPlace.name.ilike(pattern) | models.WorkPlace.address.ilike(pattern)


async def count(db: AsyncSession, search: str = "", area_id: int | None = None) -> int:
  stmt = select(func.count(models.WorkPlace.id_work_place))
  if search:
    stmt = stmt.where(_search_filter(search))
  if area_id is not None:
    stmt = stmt.where(models.WorkPlace.area_id == area_id)
  return (await db.execute(stmt)).scalar_one()


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = "", area_id: int | None = None
) -> list[models.WorkPlace]:
  stmt = select(models.WorkPlace).options(selectinload(models.WorkPlace.area))
  if search:
    stmt = stmt.where(_search_filter(search))
  if area_id is not None:
    stmt = stmt.where(models.WorkPlace.area_id == area_id)
  stmt = stmt.order_by(models.WorkPlace.name).offset((page - 1) * limit).limit(limit)
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(db: AsyncSession, id: int) -> models.WorkPlace | None:
  stmt = (
    select(models.WorkPlace)
    .options(selectinload(models.WorkPlace.area))
    .where(models.WorkPlace.id_work_place == id)
  )
  return (await db.execute(stmt)).scalar_one_or_none()


async def exists_by_name(db: AsyncSession, name: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.WorkPlace).where(models.WorkPlace.name == name)
  if exclude_id is not None:
    stmt = stmt.where(models.WorkPlace.id_work_place != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def exists_by_code(db: AsyncSession, code: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.WorkPlace).where(models.WorkPlace.code == code)
  if exclude_id is not None:
    stmt = stmt.where(models.WorkPlace.id_work_place != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def get_area_by_id(db: AsyncSession, id: int) -> models.Area | None:
  return await db.get(models.Area, id)


async def count_collaborators(db: AsyncSession, work_place_id: int) -> int:
  stmt = select(func.count()).select_from(models.CollaboratorWorkPlace).where(
    models.CollaboratorWorkPlace.work_place_id == work_place_id
  )
  return (await db.execute(stmt)).scalar_one()


async def create(db: AsyncSession, data: dict) -> models.WorkPlace:
  entity = models.WorkPlace(**data)
  db.add(entity)
  await db.flush()
  return await get_by_id(db, entity.id_work_place)


async def update(db: AsyncSession, entity: models.WorkPlace, data: dict) -> models.WorkPlace:
  for key, value in data.items():
    setattr(entity, key, value)
  await db.flush()
  # El FK cambia, pero la relación ya cargada conserva el objeto viejo.
  db.expire(entity, ["area"])
  return await get_by_id(db, entity.id_work_place)


async def delete(db: AsyncSession, entity: models.WorkPlace) -> None:
  await db.delete(entity)
  await db.flush()
