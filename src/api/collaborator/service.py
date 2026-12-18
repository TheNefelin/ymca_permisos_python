import csv
import io
import re

from sqlalchemy.ext.asyncio import AsyncSession

from src.core import audit
from src.core.exceptions import BadRequestError, ConflictError, NotFoundError
from src.core.rut import is_valid_rut
from src.models import models
from src.schemas import dtos

from . import repository

_RUT_PATTERN = re.compile(r"^[0-9]{1,8}-[0-9K]$")


async def get_all(
  db: AsyncSession, page: int = 1, limit: int = 20, search: str = "",
  area_id: int | None = None, work_place_id: int | None = None,
  work_place_scope: list[int] | None = None,
) -> dtos.PaginationResponse[dtos.CollaboratorResponse]:
  total = await repository.count(db, search, area_id, work_place_id, work_place_scope)
  entities = await repository.get_all(db, page, limit, search, area_id, work_place_id, work_place_scope)
  items = [dtos.CollaboratorResponse.model_validate(e) for e in entities]
  return dtos.PaginationResponse(page=page, limit=limit, total=total, items=items)


async def get_by_id(
  db: AsyncSession, id: int, work_place_scope: list[int] | None = None
) -> dtos.CollaboratorResponse:
  entity = await repository.get_by_id(db, id, work_place_scope)
  if not entity:
    raise NotFoundError("Colaborador")
  return dtos.CollaboratorResponse.model_validate(entity)


async def get_union_statuses(db: AsyncSession) -> list[dtos.UnionStatusResponse]:
  entities = await repository.get_union_statuses(db)
  return [dtos.UnionStatusResponse.model_validate(e) for e in entities]


async def create(db: AsyncSession, data: dtos.CollaboratorRequest) -> dtos.CollaboratorResponse:
  _validate(data)
  if await repository.get_by_rut(db, data.rut):
    raise ConflictError(f"El RUT '{data.rut}' ya existe")

  union_status = await repository.get_union_status_by_id(db, data.union_status_id)
  if not union_status:
    raise NotFoundError("Estatus sindical")
  if data.position_id is not None and not await repository.get_position_by_id(db, data.position_id):
    raise NotFoundError("Cargo")

  work_places = await _get_work_places(db, data.work_place_ids)
  entity = await repository.create(db, _payload(data), work_places)
  await audit.record(
    db,
    action=audit.CREATE,
    entity="collaborator",
    entity_id=entity.id_collaborator,
    new_values=_snapshot(entity),
  )
  return dtos.CollaboratorResponse.model_validate(entity)


async def update(db: AsyncSession, id: int, data: dtos.CollaboratorRequest) -> dtos.CollaboratorResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Colaborador")

  _validate(data)
  if await repository.get_by_rut(db, data.rut, exclude_id=id):
    raise ConflictError(f"El RUT '{data.rut}' ya existe")

  union_status = await repository.get_union_status_by_id(db, data.union_status_id)
  if not union_status:
    raise NotFoundError("Estatus sindical")
  if data.position_id is not None and not await repository.get_position_by_id(db, data.position_id):
    raise NotFoundError("Cargo")

  work_places = await _get_work_places(db, data.work_place_ids)
  old_values = _snapshot(entity)
  entity = await repository.update(db, entity, _payload(data), work_places)
  new_values = _snapshot(entity)
  if old_values != new_values:
    await audit.record(
      db,
      action=audit.UPDATE,
      entity="collaborator",
      entity_id=entity.id_collaborator,
      old_values=old_values,
      new_values=new_values,
    )
  return dtos.CollaboratorResponse.model_validate(entity)


async def delete(db: AsyncSession, id: int) -> None:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Colaborador")

  if await repository.count_users(db, id) > 0:
    raise ConflictError("El colaborador tiene un usuario vinculado: elimínalo o reasígnalo primero")
  if await repository.count_permissions(db, id) > 0:
    raise ConflictError("El colaborador tiene permisos registrados: no se puede eliminar")

  await audit.record(
    db,
    action=audit.DELETE,
    entity="collaborator",
    entity_id=id,
    old_values=_snapshot(entity),
  )
  await repository.delete(db, entity)


def _validate(data: dtos.CollaboratorRequest) -> None:
  if not _RUT_PATTERN.fullmatch(data.rut):
    raise BadRequestError("El RUT debe tener el formato 12345678-9")
  if not is_valid_rut(data.rut):
    raise BadRequestError("El RUT no es válido")


def _payload(data: dtos.CollaboratorRequest) -> dict:
  return data.model_dump(exclude={"work_place_ids"})


def _snapshot(entity: models.Collaborator) -> dict:
  return {
    "rut": entity.rut,
    "first_name": entity.first_name,
    "last_name": entity.last_name,
    "maternal_last_name": entity.maternal_last_name,
    "union_status_id": entity.union_status_id,
    "position_id": entity.position_id,
    "work_place_ids": sorted(work_place.id_work_place for work_place in entity.work_places),
  }


async def _get_work_places(db: AsyncSession, ids: list[int]) -> list[models.WorkPlace]:
  unique_ids = sorted(set(ids))
  if not unique_ids:
    return []
  work_places = await repository.get_work_places_by_ids(db, unique_ids)
  if len(work_places) != len(unique_ids):
    raise NotFoundError("Lugar de trabajo")
  return work_places


IMPORT_COLUMNS = (
  "rut", "first_name", "last_name", "maternal_last_name", "union_status", "position", "work_places",
)
IMPORT_REQUIRED_COLUMNS = ("rut", "first_name", "last_name")
DEFAULT_UNION_STATUS = "No sindicalizado"


def import_template() -> str:
  buffer = io.StringIO()
  writer = csv.writer(buffer)
  writer.writerow(IMPORT_COLUMNS)
  writer.writerow([
    "12345678-5", "Ana", "Pérez", "Soto", "No sindicalizado",
    "Secretario/a Administrativo", "Lugar de Trabajo 01|Lugar de Trabajo 02",
  ])
  return buffer.getvalue()


async def import_csv(db: AsyncSession, content: str) -> dtos.CollaboratorImportResponse:
  reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")))
  headers = {(name or "").strip().lower() for name in (reader.fieldnames or [])}
  missing = [column for column in IMPORT_REQUIRED_COLUMNS if column not in headers]
  if missing:
    raise BadRequestError(f"Faltan columnas obligatorias: {', '.join(missing)}")

  created = updated = 0
  failed: list[dtos.CollaboratorImportError] = []

  for index, raw in enumerate(reader, start=2):
    row = {(key or "").strip().lower(): (value or "").strip() for key, value in raw.items()}
    rut = row.get("rut", "").upper()
    if not any(row.values()):
      continue
    try:
      data = await _build_import_request(db, row)
      existing = await repository.get_by_rut(db, data.rut)
      if existing:
        await update(db, existing.id_collaborator, data)
        updated += 1
      else:
        await create(db, data)
        created += 1
    except (BadRequestError, ConflictError, NotFoundError) as error:
      failed.append(dtos.CollaboratorImportError(
        row=index, rut=rut or None, detail=getattr(error, "detail", str(error)),
      ))

  return dtos.CollaboratorImportResponse(created=created, updated=updated, failed=failed)


async def _build_import_request(db: AsyncSession, row: dict) -> dtos.CollaboratorRequest:
  union_name = row.get("union_status") or DEFAULT_UNION_STATUS
  union_status = await repository.get_union_status_by_name(db, union_name)
  if not union_status:
    raise NotFoundError(f"Estatus sindical '{union_name}'")

  position_name = row.get("position")
  if not position_name:
    raise BadRequestError("El cargo es obligatorio")
  position = await repository.get_position_by_name(db, position_name)
  if not position:
    raise NotFoundError(f"Cargo '{position_name}'")
  position_id = position.id_position

  place_names = [name.strip() for name in (row.get("work_places") or "").split("|") if name.strip()]
  places = await repository.get_work_places_by_names(db, place_names)
  found = {place.name.lower() for place in places}
  unknown = [name for name in place_names if name.lower() not in found]
  if unknown:
    raise NotFoundError(f"Lugar de trabajo '{', '.join(unknown)}'")

  return dtos.CollaboratorRequest(
    rut=row.get("rut", ""),
    first_name=row.get("first_name", ""),
    last_name=row.get("last_name", ""),
    maternal_last_name=row.get("maternal_last_name") or None,
    union_status_id=union_status.id_union_status,
    position_id=position_id,
    work_place_ids=[place.id_work_place for place in places],
  )
