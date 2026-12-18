from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models import models


def _search_filter(search: str):
  pattern = f"%{search}%"
  return (
    models.Collaborator.first_name.ilike(pattern)
    | models.Collaborator.last_name.ilike(pattern)
    | models.Collaborator.rut.ilike(pattern)
  )


def _relation_filters(
  area_id: int | None, work_place_id: int | None, work_place_scope: list[int] | None = None
):
  filters = []
  if area_id is not None:
    filters.append(models.Collaborator.work_places.any(models.WorkPlace.area_id == area_id))
  if work_place_id is not None:
    filters.append(models.Collaborator.work_places.any(models.WorkPlace.id_work_place == work_place_id))
  if work_place_scope is not None:
    filters.append(
      models.Collaborator.work_places.any(models.WorkPlace.id_work_place.in_(work_place_scope))
    )
  return filters


async def count(
  db: AsyncSession, search: str = "", area_id: int | None = None,
  work_place_id: int | None = None, work_place_scope: list[int] | None = None,
) -> int:
  stmt = select(func.count(models.Collaborator.id_collaborator))
  if search:
    stmt = stmt.where(_search_filter(search))
  for filter_ in _relation_filters(area_id, work_place_id, work_place_scope):
    stmt = stmt.where(filter_)
  return (await db.execute(stmt)).scalar_one()


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = "",
  area_id: int | None = None, work_place_id: int | None = None,
  work_place_scope: list[int] | None = None,
) -> list[models.Collaborator]:
  stmt = (
    select(models.Collaborator)
    .options(
      selectinload(models.Collaborator.union_status),
      selectinload(models.Collaborator.position),
      selectinload(models.Collaborator.work_places).selectinload(models.WorkPlace.area),
    )
  )
  if search:
    stmt = stmt.where(_search_filter(search))
  for filter_ in _relation_filters(area_id, work_place_id, work_place_scope):
    stmt = stmt.where(filter_)
  stmt = (
    stmt.order_by(models.Collaborator.last_name, models.Collaborator.first_name)
    .offset((page - 1) * limit)
    .limit(limit)
  )
  return list((await db.execute(stmt)).scalars().all())


async def get_by_id(
  db: AsyncSession, id: int, work_place_scope: list[int] | None = None
) -> models.Collaborator | None:
  stmt = (
    select(models.Collaborator)
    .options(
      selectinload(models.Collaborator.union_status),
      selectinload(models.Collaborator.position),
      selectinload(models.Collaborator.work_places).selectinload(models.WorkPlace.area),
    )
    .where(models.Collaborator.id_collaborator == id)
  )
  if work_place_scope is not None:
    stmt = stmt.where(
      models.Collaborator.work_places.any(models.WorkPlace.id_work_place.in_(work_place_scope))
    )
  return (await db.execute(stmt)).scalar_one_or_none()


async def get_by_rut(db: AsyncSession, rut: str, exclude_id: int | None = None) -> models.Collaborator | None:
  stmt = select(models.Collaborator).where(models.Collaborator.rut == rut)
  if exclude_id is not None:
    stmt = stmt.where(models.Collaborator.id_collaborator != exclude_id)
  return (await db.execute(stmt)).scalar_one_or_none()


async def get_union_statuses(db: AsyncSession) -> list[models.UnionStatus]:
  stmt = select(models.UnionStatus).order_by(models.UnionStatus.name)
  return list((await db.execute(stmt)).scalars().all())


async def get_union_status_by_id(db: AsyncSession, id: int) -> models.UnionStatus | None:
  return await db.get(models.UnionStatus, id)


async def get_position_by_id(db: AsyncSession, id: int) -> models.Position | None:
  return await db.get(models.Position, id)


async def get_union_status_by_name(db: AsyncSession, name: str) -> models.UnionStatus | None:
  stmt = select(models.UnionStatus).where(func.lower(models.UnionStatus.name) == name.lower())
  return (await db.execute(stmt)).scalar_one_or_none()


async def get_position_by_name(db: AsyncSession, name: str) -> models.Position | None:
  stmt = select(models.Position).where(func.lower(models.Position.name) == name.lower())
  return (await db.execute(stmt)).scalar_one_or_none()


async def get_work_places_by_names(db: AsyncSession, names: list[str]) -> list[models.WorkPlace]:
  if not names:
    return []
  stmt = select(models.WorkPlace).where(
    func.lower(models.WorkPlace.name).in_([name.lower() for name in names])
  )
  return list((await db.execute(stmt)).scalars().all())


async def get_work_places_by_ids(db: AsyncSession, ids: list[int]) -> list[models.WorkPlace]:
  if not ids:
    return []
  stmt = select(models.WorkPlace).where(models.WorkPlace.id_work_place.in_(ids))
  return list((await db.execute(stmt)).scalars().all())


async def count_users(db: AsyncSession, collaborator_id: int) -> int:
  stmt = select(func.count(models.User.id_user)).where(models.User.collaborator_id == collaborator_id)
  return (await db.execute(stmt)).scalar_one()


async def count_permissions(db: AsyncSession, collaborator_id: int) -> int:
  stmt = select(func.count(models.Permission.id_permission)).where(
    models.Permission.collaborator_id == collaborator_id
  )
  return (await db.execute(stmt)).scalar_one()


async def create(db: AsyncSession, data: dict, work_places: list[models.WorkPlace]) -> models.Collaborator:
  entity = models.Collaborator(**data)
  entity.work_places = work_places
  db.add(entity)
  await db.flush()
  return await get_by_id(db, entity.id_collaborator)


async def update(
  db: AsyncSession, entity: models.Collaborator, data: dict, work_places: list[models.WorkPlace]
) -> models.Collaborator:
  for key, value in data.items():
    setattr(entity, key, value)
  entity.work_places = work_places
  await db.flush()
  # El FK cambia, pero las relaciones ya cargadas conservan el objeto viejo.
  db.expire(entity, ["union_status", "work_places"])
  return await get_by_id(db, entity.id_collaborator)


async def delete(db: AsyncSession, entity: models.Collaborator) -> None:
  await db.delete(entity)
  await db.flush()
