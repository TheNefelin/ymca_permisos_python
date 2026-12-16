from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def count(db: AsyncSession, search: str = "") -> int:
  stmt = select(func.count(models.UserRole.id_user_role))
  if search:
    stmt = stmt.where(models.UserRole.name.ilike(f"%{search}%"))
  return (await db.execute(stmt)).scalar_one()


async def get_all(db: AsyncSession, page: int = 1, limit: int = 20, search: str = "") -> list[models.UserRole]:
  stmt = select(models.UserRole)
  if search:
    stmt = stmt.where(models.UserRole.name.ilike(f"%{search}%"))
  stmt = stmt.order_by(models.UserRole.name).offset((page - 1) * limit).limit(limit)
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(db: AsyncSession, id: int) -> models.UserRole | None:
  stmt = select(models.UserRole).where(models.UserRole.id_user_role == id)
  return (await db.execute(stmt)).scalar_one_or_none()


async def exists_by_name(db: AsyncSession, name: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.UserRole).where(models.UserRole.name == name)
  if exclude_id is not None:
    stmt = stmt.where(models.UserRole.id_user_role != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def count_users(db: AsyncSession, role_id: int) -> int:
  stmt = select(func.count(models.User.id_user)).where(models.User.user_role_id == role_id)
  return (await db.execute(stmt)).scalar_one()


async def create(db: AsyncSession, data: dict) -> models.UserRole:
  entity = models.UserRole(**data)
  db.add(entity)
  await db.flush()
  await db.refresh(entity)
  return entity


async def update(db: AsyncSession, entity: models.UserRole, data: dict) -> models.UserRole:
  for key, value in data.items():
    setattr(entity, key, value)
  await db.flush()
  await db.refresh(entity)
  return entity


async def delete(db: AsyncSession, entity: models.UserRole) -> None:
  await db.delete(entity)
  await db.flush()
