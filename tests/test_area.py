from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def test_list_areas(client: AsyncClient, db: AsyncSession):
  db.add_all([
    models.Area(name="ÁREA DOS"),
    models.Area(name="ÁREA BASE"),
  ])
  await db.flush()

  response = await client.get("/api/areas")
  assert response.status_code == 200
  assert [item["name"] for item in response.json()["items"]] == ["ÁREA BASE", "ÁREA DOS"]


async def test_search_areas(client: AsyncClient, db: AsyncSession):
  db.add_all([
    models.Area(name="ÁREA DOS"),
    models.Area(name="ÁREA UNO"),
  ])
  await db.flush()

  assert (await client.get("/api/areas?search=dos")).json()["total"] == 1
  assert (await client.get("/api/areas?search=nadie")).json()["total"] == 0


async def test_create_area(client: AsyncClient):
  response = await client.post("/api/areas", json={"name": "ÁREA DOS"})
  assert response.status_code == 201
  assert response.json()["name"] == "ÁREA DOS"
  assert response.json()["is_enabled"] is True


async def test_create_area_duplicate_name(client: AsyncClient, db: AsyncSession):
  db.add(models.Area(name="ÁREA DOS"))
  await db.flush()

  response = await client.post("/api/areas", json={"name": "ÁREA DOS"})
  assert response.status_code == 409


async def test_update_area(client: AsyncClient, db: AsyncSession):
  area = models.Area(name="ÁREA DOS")
  db.add(area)
  await db.flush()

  response = await client.put(f"/api/areas/{area.id_area}", json={"name": "ÁREA TRES"})
  assert response.status_code == 200
  assert response.json()["name"] == "ÁREA TRES"


async def test_set_area_enabled(client: AsyncClient, db: AsyncSession):
  area = models.Area(name="ÁREA DOS")
  db.add(area)
  await db.flush()

  response = await client.patch(f"/api/areas/{area.id_area}/enabled", json={"is_enabled": False})
  assert response.status_code == 200
  assert response.json()["is_enabled"] is False


async def test_delete_area(client: AsyncClient, db: AsyncSession):
  area = models.Area(name="ÁREA DOS")
  db.add(area)
  await db.flush()

  response = await client.delete(f"/api/areas/{area.id_area}")
  assert response.status_code == 204
  assert (await client.get("/api/areas")).json()["items"] == []


async def test_delete_area_with_work_place(client: AsyncClient, db: AsyncSession):
  area = models.Area(name="ÁREA DOS")
  db.add(area)
  await db.flush()
  db.add(models.WorkPlace(area_id=area.id_area, name="LUGAR TRES", address="CALLE SIETE 789"))
  await db.flush()

  response = await client.delete(f"/api/areas/{area.id_area}")
  assert response.status_code == 409


async def test_area_not_found(client: AsyncClient):
  assert (await client.put("/api/areas/999", json={"name": "X"})).status_code == 404
  assert (await client.delete("/api/areas/999")).status_code == 404
