from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.collaborator import service as collaborator_service
from src.core import audit
from src.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from src.core.security import ADMIN_ROLE_NAME
from src.schemas import dtos

from . import repository

# Nombres del catálogo base (ymca_permission_statuses.name).
REQUESTED_STATUS = "Solicitado"
GRANTED_STATUS = "Concedido"
CANCELED_STATUS = "Cancelado"


def _lock_key(collaborator_id: int, year: int) -> int:
  # Namespace propio, distinto del lock de administradores (20261215).
  return 700_000_000 + collaborator_id * 10_000 + year


async def _lock_collaborator_years(
  db: AsyncSession, collaborator_id: int, years: set[int]
) -> None:
  """Serializa altas y cambios de estado del mismo colaborador y año (evita carreras de cupo)."""
  for year in sorted(years):
    await db.execute(
      text("SELECT pg_advisory_xact_lock(:key)"), {"key": _lock_key(collaborator_id, year)}
    )


def _to_response(entity) -> dtos.PermissionResponse:
  return dtos.PermissionResponse(
    id_permission=entity.id_permission,
    collaborator=dtos.PermissionCollaboratorSummary.model_validate(entity.collaborator),
    permission_status=dtos.PermissionStatusResponse.model_validate(entity.permission_status),
    details=[dtos.PermissionDetailResponse.model_validate(d) for d in entity.details],
    total_days=round(sum(float(d.permission_period.value) for d in entity.details), 1),
    created_at=entity.created_at,
    updated_at=entity.updated_at,
  )


async def _get_status_id(db: AsyncSession, name: str) -> int:
  status = await repository.get_status_by_name(db, name)
  if not status:
    raise NotFoundError(f"Estado '{name}'")
  return status.id_permission_status


async def get_all(
  db: AsyncSession, collaborator_id: int | None, year: int | None = None, page: int = 1, limit: int = 20,
  work_place_scope: list[int] | None = None, include_historical: bool = False,
) -> dtos.PaginationResponse[dtos.PermissionResponse]:
  # Valida existencia y alcance del colaborador (404 si no es visible).
  if collaborator_id is not None:
    # Valida existencia y alcance del colaborador (404 si no es visible).
    await collaborator_service.get_by_id(db, collaborator_id, work_place_scope)

  # Sin colaborador: bandeja de solicitudes pendientes (solo Solicitado).
  only_requested = collaborator_id is None and not include_historical

  total = await repository.count(
    db, collaborator_id, year, include_historical, work_place_scope, only_requested
  )
  entities = await repository.get_all(
    db, collaborator_id, year, page, limit, include_historical, work_place_scope, only_requested
  )
  return dtos.PaginationResponse(
    page=page, limit=limit, total=total, items=[_to_response(e) for e in entities],
  )


async def get_summary(
  db: AsyncSession, collaborator_id: int, year: int, work_place_scope: list[int] | None = None
) -> dtos.PermissionSummaryResponse:
  collaborator = await collaborator_service.get_by_id(db, collaborator_id, work_place_scope)

  used_days = float(await repository.sum_used_days(db, collaborator_id, year))
  pending_days = float(await repository.sum_pending_days(db, collaborator_id, year))
  limit_days = collaborator.union_status.days
  total = await repository.count(db, collaborator_id, year)

  return dtos.PermissionSummaryResponse(
    year=year,
    limit_days=limit_days,
    used_days=used_days,
    pending_days=pending_days,
    remaining_days=round(limit_days - used_days, 1),
    total_permissions=total,
  )


async def get_by_id(
  db: AsyncSession, id: int, work_place_scope: list[int] | None = None
) -> dtos.PermissionByIdResponse:
  entity = await repository.get_by_id_with_collaborator(db, id)
  if not entity:
    raise NotFoundError("Permiso")
  # Valida el alcance del colaborador dueño del permiso.
  await collaborator_service.get_by_id(db, entity.collaborator_id, work_place_scope)

  return dtos.PermissionByIdResponse(
    id_permission=entity.id_permission,
    reason=entity.reason,
    permission_status=dtos.PermissionStatusResponse.model_validate(entity.permission_status),
    details=[dtos.PermissionDetailResponse.model_validate(d) for d in entity.details],
    total_days=round(sum(float(d.permission_period.value) for d in entity.details), 1),
    collaborator=dtos.PermissionCollaboratorResponse.model_validate(entity.collaborator),
    created_at=entity.created_at,
    updated_at=entity.updated_at,
  )


async def get_catalogs(db: AsyncSession) -> dtos.PermissionCatalogsResponse:
  periods = await repository.get_periods(db)
  statuses = await repository.get_statuses(db)
  return dtos.PermissionCatalogsResponse(
    periods=[dtos.PermissionPeriodResponse.model_validate(p) for p in periods],
    statuses=[dtos.PermissionStatusResponse.model_validate(s) for s in statuses],
  )


async def create(db: AsyncSession, data: dtos.PermissionRequest) -> dtos.PermissionResponse:
  collaborator = await collaborator_service.get_by_id(db, data.collaborator_id)

  period_ids = sorted({d.permission_period_id for d in data.details})
  periods = await repository.get_periods_by_ids(db, period_ids)
  if len(periods) != len(period_ids):
    raise NotFoundError("Jornada")
  values = {p.id_permission_period: float(p.value) for p in periods}

  await _lock_collaborator_years(
    db, data.collaborator_id, {d.permission_date.year for d in data.details}
  )

  # Una fecha admite 1 jornada completa, o a lo más 1 AM + 1 PM.
  total_by_date: dict[date, float] = {}
  for detail in data.details:
    total_by_date[detail.permission_date] = round(
      total_by_date.get(detail.permission_date, 0.0) + values[detail.permission_period_id], 1
    )
  for day, total in total_by_date.items():
    if total > 1:
      raise BadRequestError(
        f"El {day} supera 1 día: solo 1 jornada completa o 1 AM + 1 PM"
      )

  # La misma regla sumando las solicitudes activas que ya existen para esa fecha.
  existing = await repository.sum_active_days_by_date(db, data.collaborator_id, list(total_by_date))
  for day, total in total_by_date.items():
    previous = float(existing.get(day, 0))
    if previous + total > 1:
      raise ConflictError(
        f"El {day} ya tiene {previous} día(s) activo(s): no se puede sumar {total}"
      )

  overlaps = await repository.find_overlapping_days(
    db, data.collaborator_id,
    [(d.permission_date, d.permission_period_id) for d in data.details],
  )
  if overlaps:
    days = ", ".join(str(day) for day, _period in overlaps)
    raise ConflictError(f"Ya existe un permiso para: {days}")

  # Misma regla que el trigger: por colaborador y año calendario.
  requested_by_year: dict[int, float] = {}
  for detail in data.details:
    year = detail.permission_date.year
    requested_by_year[year] = round(
      requested_by_year.get(year, 0.0) + values[detail.permission_period_id], 1
    )

  limit = collaborator.union_status.days
  for year, requested in requested_by_year.items():
    used = float(await repository.sum_used_days(db, data.collaborator_id, year))
    if used + requested > limit:
      raise BadRequestError(
        f"Excede el tope de {limit} días de {year}: usados {used}, solicitados {requested}"
      )

  entity = await repository.create(
    db, data.collaborator_id, await _get_status_id(db, REQUESTED_STATUS), data.reason,
    [d.model_dump() for d in data.details],
  )
  await audit.record(
    db,
    action=audit.CREATE,
    entity="permission",
    entity_id=entity.id_permission,
    new_values={
      "collaborator_id": entity.collaborator_id,
      "permission_status_id": entity.permission_status_id,
      "reason": entity.reason,
      "details": [
        {"permission_date": str(d.permission_date), "permission_period_id": d.permission_period_id}
        for d in entity.details
      ],
    },
  )
  return _to_response(entity)


async def grant(db: AsyncSession, id: int) -> dtos.PermissionResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Permiso")
  if entity.permission_status.name != REQUESTED_STATUS:
    raise BadRequestError("Solo se puede conceder un permiso en estado Solicitado")

  await _lock_collaborator_years(
    db, entity.collaborator_id, {d.permission_date.year for d in entity.details}
  )

  old_status = entity.permission_status_id
  entity = await repository.update(
    db, entity, {"permission_status_id": await _get_status_id(db, GRANTED_STATUS)}
  )
  await audit.record(
    db,
    action=audit.UPDATE,
    entity="permission",
    entity_id=entity.id_permission,
    old_values={"permission_status_id": old_status},
    new_values={"permission_status_id": entity.permission_status_id},
  )
  return _to_response(entity)


async def cancel(db: AsyncSession, id: int, role_name: str) -> dtos.PermissionResponse:
  entity = await repository.get_by_id(db, id)
  if not entity:
    raise NotFoundError("Permiso")
  if not entity.permission_status.is_operational:
    raise BadRequestError("El permiso ya está cerrado")
  # Por ahora Director y Secretario comparten permisos; un concedido solo lo anula Admin.
  if entity.permission_status.name == GRANTED_STATUS and role_name != ADMIN_ROLE_NAME:
    raise ForbiddenError("Solo Administrador/a puede anular un permiso concedido")

  await _lock_collaborator_years(
    db, entity.collaborator_id, {d.permission_date.year for d in entity.details}
  )

  old_status = entity.permission_status_id
  entity = await repository.update(
    db, entity, {"permission_status_id": await _get_status_id(db, CANCELED_STATUS)}
  )
  await audit.record(
    db,
    action=audit.UPDATE,
    entity="permission",
    entity_id=entity.id_permission,
    old_values={"permission_status_id": old_status},
    new_values={"permission_status_id": entity.permission_status_id},
  )
  return _to_response(entity)
