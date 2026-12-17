from datetime import date
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def _seed_catalogs(db: AsyncSession):
  full = models.PermissionPeriod(name="Jornada completa", value=Decimal("1.0"))
  half = models.PermissionPeriod(name="Medio día AM", value=Decimal("0.5"))
  requested = models.PermissionStatus(name="Solicitado", counts_toward_limit=False)
  granted = models.PermissionStatus(name="Concedido", counts_toward_limit=True)
  db.add_all([full, half, requested, granted])
  await db.flush()
  return full, half, requested, granted


async def _seed_collaborator(db: AsyncSession) -> models.Collaborator:
  collaborator = models.Collaborator(
    rut="11111111-1", first_name="Ana", last_name="Pérez", union_status_id=1
  )
  db.add(collaborator)
  await db.flush()
  return collaborator


async def test_list_permissions_by_collaborator_and_year(client: AsyncClient, db: AsyncSession):
  full, half, requested, granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)
  db.add_all([
    models.Permission(
      collaborator_id=collaborator.id_collaborator, permission_date=date(2026, 3, 10),
      permission_period_id=full.id_permission_period,
      permission_status_id=granted.id_permission_status,
    ),
    models.Permission(
      collaborator_id=collaborator.id_collaborator, permission_date=date(2026, 7, 1),
      permission_period_id=half.id_permission_period,
      permission_status_id=requested.id_permission_status,
    ),
    models.Permission(
      collaborator_id=collaborator.id_collaborator, permission_date=date(2025, 12, 31),
      permission_period_id=full.id_permission_period,
      permission_status_id=granted.id_permission_status,
    ),
  ])
  await db.flush()

  body = (
    await client.get(f"/api/permissions?collaborator_id={collaborator.id_collaborator}&year=2026")
  ).json()
  assert body["total"] == 2
  assert [item["permission_date"] for item in body["items"]] == ["2026-07-01", "2026-03-10"]
  assert body["items"][1]["permission_status"]["name"] == "Concedido"
  assert body["items"][1]["permission_period"]["name"] == "Jornada completa"


async def test_permission_summary_counts_only_granted(client: AsyncClient, db: AsyncSession):
  full, half, requested, granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)
  db.add_all([
    models.Permission(
      collaborator_id=collaborator.id_collaborator, permission_date=date(2026, 3, 10),
      permission_period_id=full.id_permission_period,
      permission_status_id=granted.id_permission_status,
    ),
    models.Permission(
      collaborator_id=collaborator.id_collaborator, permission_date=date(2026, 4, 1),
      permission_period_id=half.id_permission_period,
      permission_status_id=granted.id_permission_status,
    ),
    models.Permission(
      collaborator_id=collaborator.id_collaborator, permission_date=date(2026, 5, 1),
      permission_period_id=full.id_permission_period,
      permission_status_id=requested.id_permission_status,
    ),
  ])
  await db.flush()

  body = (
    await client.get(f"/api/permissions/summary/{collaborator.id_collaborator}?year=2026")
  ).json()
  assert body == {
    "year": 2026,
    "limit_days": 5,
    "used_days": 1.5,
    "remaining_days": 3.5,
    "total_permissions": 3,
  }


async def test_permissions_unknown_collaborator(client: AsyncClient):
  assert (await client.get("/api/permissions?collaborator_id=999")).status_code == 404
  assert (await client.get("/api/permissions/summary/999")).status_code == 404
