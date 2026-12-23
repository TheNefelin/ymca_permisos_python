from datetime import date
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import get_current_user
from src.main import app
from src.models import models


async def _seed_work_place(
  db: AsyncSession, area_name: str = "ÁREA UNO", name: str = "LUGAR UNO",
  address: str = "CALLE UNO 123, CIUDAD TEST",
) -> models.WorkPlace:
  area = models.Area(name=area_name)
  db.add(area)
  await db.flush()
  work_place = models.WorkPlace(area_id=area.id_area, name=name, address=address)
  db.add(work_place)
  await db.flush()
  return work_place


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


async def _seed_permission(
  db: AsyncSession,
  collaborator: models.Collaborator,
  status: models.PermissionStatus,
  permission_date: date,
  period: models.PermissionPeriod,
) -> models.Permission:
  header = models.Permission(
    collaborator_id=collaborator.id_collaborator,
    permission_status_id=status.id_permission_status,
  )
  db.add(header)
  await db.flush()
  db.add(models.PermissionDetail(
    permission_id=header.id_permission,
    collaborator_id=collaborator.id_collaborator,
    permission_date=permission_date,
    permission_period_id=period.id_permission_period,
  ))
  await db.flush()
  return header


async def test_list_permissions_by_collaborator_and_year(client: AsyncClient, db: AsyncSession):
  full, half, requested, granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)
  await _seed_permission(db, collaborator, granted, date(2026, 3, 10), full)
  await _seed_permission(db, collaborator, requested, date(2026, 7, 1), half)
  await _seed_permission(db, collaborator, granted, date(2025, 12, 31), full)
  canceled = models.PermissionStatus(name="Cancelado", counts_toward_limit=False, is_operational=False)
  db.add(canceled)
  await db.flush()
  await _seed_permission(db, collaborator, canceled, date(2026, 8, 1), full)

  body = (
    await client.get(f"/api/permissions?collaborator_id={collaborator.id_collaborator}&year=2026")
  ).json()
  assert body["total"] == 2
  assert [item["details"][0]["permission_date"] for item in body["items"]] == ["2026-07-01", "2026-03-10"]
  assert body["items"][0]["total_days"] == 0.5
  assert body["items"][0]["permission_status"]["name"] == "Solicitado"
  assert body["items"][1]["permission_status"]["name"] == "Concedido"

  history = (
    await client.get(
      f"/api/permissions?collaborator_id={collaborator.id_collaborator}&year=2026&include_historical=true"
    )
  ).json()
  assert history["total"] == 3

  all_years = (
    await client.get(f"/api/permissions?collaborator_id={collaborator.id_collaborator}")
  ).json()
  assert all_years["total"] == 3


async def test_permission_summary_counts_only_granted(client: AsyncClient, db: AsyncSession):
  full, half, requested, granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)
  await _seed_permission(db, collaborator, granted, date(2026, 3, 10), full)
  await _seed_permission(db, collaborator, granted, date(2026, 4, 1), half)
  await _seed_permission(db, collaborator, requested, date(2026, 5, 1), full)

  body = (
    await client.get(f"/api/permissions/summary/{collaborator.id_collaborator}?year=2026")
  ).json()
  assert body == {
    "year": 2026,
    "limit_days": 5,
    "used_days": 1.5,
    "pending_days": 1.0,
    "remaining_days": 3.5,
    "total_permissions": 3,
  }


async def test_permissions_unknown_collaborator(client: AsyncClient):
  assert (await client.get("/api/permissions?collaborator_id=999")).status_code == 404
  assert (await client.get("/api/permissions/summary/999")).status_code == 404


async def test_list_all_requested_permissions_without_collaborator(
  client: AsyncClient, db: AsyncSession
):
  full, _half, requested, granted = await _seed_catalogs(db)
  first = await _seed_collaborator(db)
  second = models.Collaborator(
    rut="22222222-2", first_name="Luis", last_name="Gómez", union_status_id=1
  )
  db.add(second)
  await db.flush()
  await _seed_permission(db, first, requested, date(2026, 3, 10), full)
  await _seed_permission(db, second, granted, date(2026, 3, 11), full)

  body = (await client.get("/api/permissions")).json()
  assert body["total"] == 1
  assert body["items"][0]["permission_status"]["name"] == "Solicitado"
  assert body["items"][0]["collaborator"]["rut"] == "11111111-1"


async def test_list_all_permissions_scoped_for_director(
  client: AsyncClient, db: AsyncSession
):
  full, _half, requested, _granted = await _seed_catalogs(db)
  north = await _seed_work_place(db, area_name="ÁREA NORTE", name="LUGAR NORTE")
  south = await _seed_work_place(
    db, area_name="ÁREA SUR", name="LUGAR SUR", address="CALLE SUR 456, CIUDAD TEST"
  )

  viewer = models.Collaborator(
    rut="33333333-3", first_name="Dir", last_name="Actor", union_status_id=1
  )
  viewer.work_places.append(north)
  in_north = models.Collaborator(
    rut="11111111-1", first_name="Ana", last_name="Norte", union_status_id=1
  )
  in_north.work_places.append(north)
  in_south = models.Collaborator(
    rut="22222222-2", first_name="Luis", last_name="Sur", union_status_id=1
  )
  in_south.work_places.append(south)
  db.add_all([viewer, in_north, in_south])
  await db.flush()
  await _seed_permission(db, in_north, requested, date(2026, 3, 10), full)
  await _seed_permission(db, in_south, requested, date(2026, 3, 11), full)

  director_role = await db.get(models.UserRole, 2)
  director = models.User(
    email="director@test.com", user_role=director_role, collaborator_id=viewer.id_collaborator
  )
  db.add(director)
  await db.flush()
  app.dependency_overrides[get_current_user] = lambda: director

  body = (await client.get("/api/permissions")).json()
  assert [item["collaborator"]["rut"] for item in body["items"]] == ["11111111-1"]


async def test_get_permission_by_id(client: AsyncClient, db: AsyncSession):
  full, _half, requested, _granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)
  permission = await _seed_permission(db, collaborator, requested, date(2026, 3, 10), full)

  response = await client.get(f"/api/permissions/{permission.id_permission}")
  assert response.status_code == 200

  body = response.json()
  assert body["total_days"] == 1.0
  assert body["details"][0]["permission_date"] == "2026-03-10"
  assert body["collaborator"]["rut"] == "11111111-1"
  assert body["collaborator"]["union_status"]["days"] == 5
  assert (await client.get("/api/permissions/999")).status_code == 404


async def test_permission_catalogs(client: AsyncClient, db: AsyncSession):
  await _seed_catalogs(db)

  body = (await client.get("/api/permissions/catalogs")).json()
  assert [p["name"] for p in body["periods"]] == ["Jornada completa", "Medio día AM"]
  assert body["periods"][0]["value"] == 1.0
  assert [s["name"] for s in body["statuses"]] == ["Solicitado", "Concedido"]


async def test_create_permission(client: AsyncClient, db: AsyncSession):
  full, half, _requested, _granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)

  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "reason": "Trámite",
    "details": [
      {"permission_date": "2026-03-10", "permission_period_id": full.id_permission_period},
      {"permission_date": "2026-03-11", "permission_period_id": half.id_permission_period},
    ],
  })
  assert response.status_code == 201

  body = response.json()
  assert body["total_days"] == 1.5
  assert body["permission_status"]["name"] == "Solicitado"
  assert [d["permission_date"] for d in body["details"]] == ["2026-03-10", "2026-03-11"]


async def test_create_permission_exceeds_limit(client: AsyncClient, db: AsyncSession):
  full, half, _requested, granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)  # tope 5 días
  for day in range(1, 5):
    await _seed_permission(db, collaborator, granted, date(2026, 1, day), full)
  await _seed_permission(db, collaborator, granted, date(2026, 1, 10), half)

  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "details": [{"permission_date": "2026-02-01", "permission_period_id": full.id_permission_period}],
  })
  assert response.status_code == 400


async def test_create_permission_duplicate_day(client: AsyncClient, db: AsyncSession):
  full, _half, _requested, granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)
  await _seed_permission(db, collaborator, granted, date(2026, 3, 10), full)

  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "details": [{"permission_date": "2026-03-10", "permission_period_id": full.id_permission_period}],
  })
  assert response.status_code == 409


async def test_cancelled_permission_does_not_block_new_one(client: AsyncClient, db: AsyncSession):
  full, _half, _requested, granted = await _seed_catalogs(db)
  db.add(models.PermissionStatus(name="Cancelado", counts_toward_limit=False, is_operational=False))
  await db.flush()
  collaborator = await _seed_collaborator(db)
  permission = await _seed_permission(db, collaborator, granted, date(2026, 12, 21), full)

  assert (await client.patch(f"/api/permissions/{permission.id_permission}/cancel")).status_code == 200

  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "details": [{"permission_date": "2026-12-21", "permission_period_id": full.id_permission_period}],
  })
  assert response.status_code == 201


async def test_create_permission_more_than_one_day_per_date(client: AsyncClient, db: AsyncSession):
  full, half, _requested, _granted = await _seed_catalogs(db)
  collaborator = await _seed_collaborator(db)

  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "details": [
      {"permission_date": "2026-03-10", "permission_period_id": full.id_permission_period},
      {"permission_date": "2026-03-10", "permission_period_id": half.id_permission_period},
    ],
  })
  assert response.status_code == 400


async def test_same_date_across_requests(client: AsyncClient, db: AsyncSession):
  full, half, _requested, granted = await _seed_catalogs(db)
  pm = models.PermissionPeriod(name="Medio día PM", value=Decimal("0.5"))
  db.add(pm)
  await db.flush()
  collaborator = await _seed_collaborator(db)
  await _seed_permission(db, collaborator, granted, date(2026, 3, 10), full)
  await _seed_permission(db, collaborator, granted, date(2026, 3, 11), half)

  # Ya hay una jornada completa ese día: no se puede sumar otra.
  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "details": [{"permission_date": "2026-03-10", "permission_period_id": half.id_permission_period}],
  })
  assert response.status_code == 409

  # AM concedido + PM solicitado = 1 día: permitido.
  response = await client.post("/api/permissions", json={
    "collaborator_id": collaborator.id_collaborator,
    "details": [{"permission_date": "2026-03-11", "permission_period_id": pm.id_permission_period}],
  })
  assert response.status_code == 201


async def test_grant_and_cancel_permission(client: AsyncClient, db: AsyncSession):
  full, _half, requested, _granted = await _seed_catalogs(db)
  db.add(models.PermissionStatus(name="Cancelado", counts_toward_limit=False, is_operational=False))
  await db.flush()
  collaborator = await _seed_collaborator(db)
  permission = await _seed_permission(db, collaborator, requested, date(2026, 3, 10), full)

  granted = await client.patch(f"/api/permissions/{permission.id_permission}/grant")
  assert granted.status_code == 200
  assert granted.json()["permission_status"]["name"] == "Concedido"
  assert (await client.patch(f"/api/permissions/{permission.id_permission}/grant")).status_code == 400

  canceled = await client.patch(f"/api/permissions/{permission.id_permission}/cancel")
  assert canceled.status_code == 200
  assert canceled.json()["permission_status"]["name"] == "Cancelado"
  assert (await client.patch(f"/api/permissions/{permission.id_permission}/cancel")).status_code == 400


async def test_director_can_cancel_requested_but_not_granted(client: AsyncClient, db: AsyncSession):
  full, _half, requested, granted = await _seed_catalogs(db)
  db.add(models.PermissionStatus(name="Cancelado", counts_toward_limit=False, is_operational=False))
  await db.flush()
  collaborator = await _seed_collaborator(db)
  pending = await _seed_permission(db, collaborator, requested, date(2026, 3, 10), full)
  approved = await _seed_permission(db, collaborator, granted, date(2026, 3, 11), full)

  director_role = await db.get(models.UserRole, 2)
  director = models.User(email="director@test.com", user_role=director_role)
  db.add(director)
  await db.flush()
  app.dependency_overrides[get_current_user] = lambda: director

  assert (await client.patch(f"/api/permissions/{pending.id_permission}/grant")).status_code == 403
  assert (await client.patch(f"/api/permissions/{approved.id_permission}/cancel")).status_code == 403
  assert (await client.patch(f"/api/permissions/{pending.id_permission}/cancel")).status_code == 200
