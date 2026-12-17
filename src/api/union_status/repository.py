from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def count(db: AsyncSession, search: str = "") -> int:
  stmt = select(func.count(models.UnionStatus.id_union_status))
  if search:
    stmt = stmt.where(models.UnionStatus.name.ilike(f"%{search}%"))
  return (await db.execute(stmt)).scalar_one()


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = ""
) -> list[models.UnionStatus]:
  stmt = select(models.UnionStatus)
  if search:
    stmt = stmt.where(models.UnionStatus.name.ilike(f"%{search}%"))
  stmt = stmt.order_by(models.UnionStatus.name).offset((page - 1) * limit).limit(limit)
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(db: AsyncSession, id: int) -> models.UnionStatus | None:
  return await db.get(models.UnionStatus, id)


async def exists_by_name(db: AsyncSession, name: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.UnionStatus).where(models.UnionStatus.name == name)
  if exclude_id is not None:
    stmt = stmt.where(models.UnionStatus.id_union_status != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def count_collaborators(db: AsyncSession, union_status_id: int) -> int:
  stmt = select(func.count(models.Collaborator.id_collaborator)).where(
    models.Collaborator.union_status_id == union_status_id
  )
  return (await db.execute(stmt)).scalar_one()


async def create(db: AsyncSession, data: dict) -> models.UnionStatus:
  entity = models.UnionStatus(**data)
  db.add(entity)
  await db.flush()
  await db.refresh(entity)
  return entity


async def update(db: AsyncSession, entity: models.UnionStatus, data: dict) -> models.UnionStatus:
  for key, value in data.items():
    setattr(entity, key, value)
  await db.flush()
  await db.refresh(entity)
  return entity


async def delete(db: AsyncSession, entity: models.UnionStatus) -> None:
  await db.delete(entity)
  await db.flush()
