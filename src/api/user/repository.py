from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models import models


def _search_filter(search: str):
  pattern = f"%{search}%"
  return or_(
    models.User.email.ilike(pattern),
    models.Collaborator.rut.ilike(pattern),
    models.Collaborator.first_name.ilike(pattern),
    models.Collaborator.last_name.ilike(pattern),
    models.Collaborator.maternal_last_name.ilike(pattern),
  )


async def count(db: AsyncSession, search: str = "") -> int:
  stmt = select(func.count(models.User.id_user))
  if search:
    stmt = (
      stmt.outerjoin(models.Collaborator, models.User.collaborator_id == models.Collaborator.id_collaborator)
      .where(_search_filter(search))
    )
  return (await db.execute(stmt)).scalar_one()


async def get_all(db: AsyncSession, page: int = 1, limit: int = 20, search: str = "") -> list[models.User]:
  stmt = select(models.User).options(
    selectinload(models.User.user_role),
    selectinload(models.User.collaborator),
  )
  if search:
    stmt = (
      stmt.outerjoin(models.Collaborator, models.User.collaborator_id == models.Collaborator.id_collaborator)
      .where(_search_filter(search))
    )
  stmt = stmt.order_by(models.User.email).offset((page - 1) * limit).limit(limit)
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(db: AsyncSession, id: int) -> models.User | None:
  stmt = (
    select(models.User)
    .options(selectinload(models.User.user_role), selectinload(models.User.collaborator))
    .where(models.User.id_user == id)
  )
  return (await db.execute(stmt)).scalar_one_or_none()


async def exists_by_email(db: AsyncSession, email: str, exclude_id: int | None = None) -> bool:
  stmt = select(models.User).where(models.User.email == email)
  if exclude_id is not None:
    stmt = stmt.where(models.User.id_user != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none() is not None


async def get_by_collaborator_id(db: AsyncSession, collaborator_id: int) -> models.User | None:
  stmt = select(models.User).where(models.User.collaborator_id == collaborator_id)
  return (await db.execute(stmt)).scalar_one_or_none()


async def count_enabled_users_by_role(db: AsyncSession, role_name: str, exclude_user_id: int | None = None) -> int:
  stmt = (
    select(func.count(models.User.id_user))
    .join(models.UserRole, models.User.user_role_id == models.UserRole.id_user_role)
    .where(models.UserRole.name == role_name, models.User.is_enabled)
  )
  if exclude_user_id is not None:
    stmt = stmt.where(models.User.id_user != exclude_user_id)
  return (await db.execute(stmt)).scalar_one()


async def update(db: AsyncSession, entity: models.User, data: dict) -> models.User:
  for key, value in data.items():
    setattr(entity, key, value)
  await db.flush()
  await db.refresh(entity)
  return entity


async def delete_sessions(db: AsyncSession, user_id: int) -> None:
  """Las sesiones son datos efímeros del usuario: se eliminan con él."""
  sessions = (await db.execute(select(models.Session).where(models.Session.user_id == user_id))).scalars().all()
  for session in sessions:
    await db.delete(session)
  await db.flush()


async def delete(db: AsyncSession, entity: models.User) -> None:
  await db.delete(entity)
  await db.flush()


async def create(db: AsyncSession, data: dict) -> models.User:
  entity = models.User(**data)
  db.add(entity)
  await db.flush()
  return await get_by_id(db, entity.id_user)
