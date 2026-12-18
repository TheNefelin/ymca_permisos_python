from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def count(db: AsyncSession, search: str = "") -> int:
  stmt = select(func.count(models.Position.id_position))
  if search:
    stmt = stmt.where(models.Position.name.ilike(f"%{search}%"))
  return (await db.execute(stmt)).scalar_one()


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = ""
) -> list[models.Position]:
  stmt = select(models.Position)
  if search:
    stmt = stmt.where(models.Position.name.ilike(f"%{search}%"))
  stmt = stmt.order_by(models.Position.name).offset((page - 1) * limit).limit(limit)
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(db: AsyncSession, id: int) -> models.Position | None:
  return await db.get(models.Position, id)


async def exists_by_name(db: AsyncSession, name: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.Position).where(models.Position.name == name)
  if exclude_id is not None:
    stmt = stmt.where(models.Position.id_position != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def count_collaborators(db: AsyncSession, position_id: int) -> int:
  stmt = select(func.count(models.Collaborator.id_collaborator)).where(
    models.Collaborator.position_id == position_id
  )
  return (await db.execute(stmt)).scalar_one()


async def create(db: AsyncSession, data: dict) -> models.Position:
  entity = models.Position(**data)
  db.add(entity)
  await db.flush()
  await db.refresh(entity)
  return entity


async def update(db: AsyncSession, entity: models.Position, data: dict) -> models.Position:
  for key, value in data.items():
    setattr(entity, key, value)
  await db.flush()
  await db.refresh(entity)
  return entity


async def delete(db: AsyncSession, entity: models.Position) -> None:
  await db.delete(entity)
  await db.flush()
