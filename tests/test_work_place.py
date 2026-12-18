from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def _seed_area(db: AsyncSession, name: str = "ÁREA UNO") -> models.Area:
  area = models.Area(name=name)
  db.add(area)
  await db.flush()
  return area


async def test_list_work_places(client: AsyncClient, db: AsyncSession):
  area = await _seed_area(db)
  db.add(models.WorkPlace(area_id=area.id_area, name="LUGAR UNO", address="CALLE UNO 123, CIUDAD TEST"))
  await db.flush()

  response = await client.get("/api/work-places")
  assert response.status_code == 200

  body = response.json()
  assert body["total"] == 1
  assert body["items"][0]["name"] == "LUGAR UNO"
  assert body["items"][0]["area"]["name"] == "ÁREA UNO"


async def test_search_work_places(client: AsyncClient, db: AsyncSession):
  area = await _seed_area(db)
  db.add_all([
    models.WorkPlace(area_id=area.id_area, name="LUGAR UNO", address="CALLE UNO 123, CIUDAD TEST"),
    models.WorkPlace(area_id=area.id_area, name="LUGAR DOS", address="CALLE CUATRO 456, CIUDAD TEST"),
  ])
  await db.flush()

  assert (await client.get("/api/work-places?search=uno")).json()["total"] == 1
  assert (await client.get("/api/work-places?search=cuatro")).json()["total"] == 1
  assert (await client.get("/api/work-places?search=nadie")).json()["total"] == 0


async def test_filter_work_places_by_area(client: AsyncClient, db: AsyncSession):
  snrsj = await _seed_area(db)
  senda = await _seed_area(db, "ÁREA DOS")
  db.add_all([
    models.WorkPlace(area_id=snrsj.id_area, name="LUGAR UNO", address="CALLE UNO 123, CIUDAD TEST"),
    models.WorkPlace(area_id=senda.id_area, name="LUGAR TRES", address="CALLE SIETE 789, CIUDAD TEST"),
  ])
  await db.flush()

  body = (await client.get(f"/api/work-places?area_id={senda.id_area}")).json()
  assert body["total"] == 1
  assert body["items"][0]["name"] == "LUGAR TRES"


async def _seed_work_place(
  db: AsyncSession, area: models.Area | None = None, code: str | None = None
) -> models.WorkPlace:
  area = area or await _seed_area(db)
  work_place = models.WorkPlace(
    area_id=area.id_area, name="LUGAR UNO", code=code, address="CALLE UNO 123, CIUDAD TEST"
  )
  db.add(work_place)
  await db.flush()
  return work_place


async def test_create_work_place(client: AsyncClient, db: AsyncSession):
  area = await _seed_area(db)

  response = await client.post("/api/work-places", json={
    "area_id": area.id_area,
    "name": "LUGAR TRES",
    "code": "SN-TEST-1",
    "address": "CALLE SIETE 789, CIUDAD TEST",
  })
  assert response.status_code == 201

  body = response.json()
  assert body["name"] == "LUGAR TRES"
  assert body["code"] == "SN-TEST-1"
  assert body["area"]["name"] == "ÁREA UNO"
  assert body["is_enabled"] is True


async def test_create_work_place_duplicate_code(client: AsyncClient, db: AsyncSession):
  area = await _seed_area(db)
  await _seed_work_place(db, area, code="SN-TEST-1")

  response = await client.post("/api/work-places", json={
    "area_id": area.id_area,
    "name": "OTRO LUGAR",
    "code": "SN-TEST-1",
    "address": "OTRA DIRECCIÓN",
  })
  assert response.status_code == 409


async def test_create_work_place_duplicate_name(client: AsyncClient, db: AsyncSession):
  area = await _seed_area(db)
  await _seed_work_place(db, area)

  response = await client.post("/api/work-places", json={
    "area_id": area.id_area,
    "name": "LUGAR UNO",
    "address": "OTRA DIRECCIÓN",
  })
  assert response.status_code == 409


async def test_create_work_place_unknown_area(client: AsyncClient):
  response = await client.post("/api/work-places", json={
    "area_id": 999,
    "name": "SIN ÁREA",
    "address": "ALGUNA DIRECCIÓN",
  })
  assert response.status_code == 404


async def test_update_work_place(client: AsyncClient, db: AsyncSession):
  work_place = await _seed_work_place(db)
  senda = await _seed_area(db, "ÁREA DOS")

  response = await client.put(f"/api/work-places/{work_place.id_work_place}", json={
    "area_id": senda.id_area,
    "name": "LUGAR TRES",
    "code": "SN-TEST-1",
    "address": "CALLE SIETE 789, CIUDAD TEST",
  })
  assert response.status_code == 200

  body = response.json()
  assert body["name"] == "LUGAR TRES"
  assert body["code"] == "SN-TEST-1"
  assert body["area"]["name"] == "ÁREA DOS"


async def test_set_work_place_enabled(client: AsyncClient, db: AsyncSession):
  work_place = await _seed_work_place(db)

  response = await client.patch(
    f"/api/work-places/{work_place.id_work_place}/enabled", json={"is_enabled": False}
  )
  assert response.status_code == 200
  assert response.json()["is_enabled"] is False


async def test_delete_work_place(client: AsyncClient, db: AsyncSession):
  work_place = await _seed_work_place(db)

  response = await client.delete(f"/api/work-places/{work_place.id_work_place}")
  assert response.status_code == 204
  assert (await client.get("/api/work-places")).json()["total"] == 0


async def test_delete_work_place_with_collaborator(client: AsyncClient, db: AsyncSession):
  work_place = await _seed_work_place(db)
  collaborator = models.Collaborator(position_id=1, 
    rut="11111111-1", first_name="Ana", last_name="Pérez", union_status_id=1
  )
  collaborator.work_places.append(work_place)
  db.add(collaborator)
  await db.flush()

  response = await client.delete(f"/api/work-places/{work_place.id_work_place}")
  assert response.status_code == 409


async def test_work_place_not_found(client: AsyncClient):
  assert (await client.put("/api/work-places/999", json={
    "area_id": 1, "name": "X", "address": "Y",
  })).status_code == 404
  assert (await client.delete("/api/work-places/999")).status_code == 404
