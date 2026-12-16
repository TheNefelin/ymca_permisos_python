from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models import models


async def get_user_by_email(db: AsyncSession, email: str) -> models.User | None:
  stmt = (
    select(models.User)
    .options(selectinload(models.User.user_role))
    .where(models.User.email == email)
  )
  return (await db.execute(stmt)).scalar_one_or_none()


async def update_user(db: AsyncSession, user: models.User, data: dict) -> models.User:
  for key, value in data.items():
    setattr(user, key, value)
  await db.flush()
  await db.refresh(user)
  # refresh() expira las relaciones: recargarla evita un lazy load fuera del contexto async.
  await db.refresh(user, ["user_role"])
  return user


async def create_session(db: AsyncSession, user_id: int, token_hash: str, expires_at: datetime) -> models.Session:
  session = models.Session(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
  db.add(session)
  await db.flush()
  return session


async def get_session_by_hash(db: AsyncSession, token_hash: str) -> models.Session | None:
  stmt = select(models.Session).where(models.Session.token_hash == token_hash)
  return (await db.execute(stmt)).scalar_one_or_none()


async def delete_session(db: AsyncSession, session: models.Session) -> None:
  await db.delete(session)
  await db.flush()


async def delete_expired_sessions(db: AsyncSession, user_id: int | None = None) -> None:
  stmt = delete(models.Session).where(models.Session.expires_at <= func.now())
  if user_id is not None:
    stmt = stmt.where(models.Session.user_id == user_id)
  await db.execute(stmt)
