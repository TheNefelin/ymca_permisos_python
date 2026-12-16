from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def count(db: AsyncSession, search: str = "") -> int:
  stmt = select(func.count(models.Area.id_area))
  if search:
    stmt = stmt.where(models.Area.name.ilike(f"%{search}%"))
  return (await db.execute(stmt)).scalar_one()


async def get_all(db: AsyncSession, page: int = 1, limit: int = 20, search: str = "") -> list[models.Area]:
  stmt = select(models.Area)
  if search:
    stmt = stmt.where(models.Area.name.ilike(f"%{search}%"))
  stmt = stmt.order_by(models.Area.name).offset((page - 1) * limit).limit(limit)
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(db: AsyncSession, id: int) -> models.Area | None:
  return await db.get(models.Area, id)


async def exists_by_name(db: AsyncSession, name: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.Area).where(models.Area.name == name)
  if exclude_id is not None:
    stmt = stmt.where(models.Area.id_area != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def count_work_places(db: AsyncSession, area_id: int) -> int:
  stmt = select(func.count(models.WorkPlace.id_work_place)).where(models.WorkPlace.area_id == area_id)
  return (await db.execute(stmt)).scalar_one()


async def create(db: AsyncSession, data: dict) -> models.Area:
  entity = models.Area(**data)
  db.add(entity)
  await db.flush()
  await db.refresh(entity)
  return entity


async def update(db: AsyncSession, entity: models.Area, data: dict) -> models.Area:
  for key, value in data.items():
    setattr(entity, key, value)
  await db.flush()
  await db.refresh(entity)
  return entity


async def delete(db: AsyncSession, entity: models.Area) -> None:
  await db.delete(entity)
  await db.flush()
