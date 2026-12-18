from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def test_list_union_statuses(client: AsyncClient, db: AsyncSession):
  db.add_all([
    models.UnionStatus(name="ESTATUS DOS", days=6),
    models.UnionStatus(name="ESTATUS UNO", days=5),
  ])
  await db.flush()

  response = await client.get("/api/union-statuses?search=ESTATUS")
  assert response.status_code == 200
  assert [item["name"] for item in response.json()["items"]] == ["ESTATUS DOS", "ESTATUS UNO"]


async def test_search_union_statuses(client: AsyncClient, db: AsyncSession):
  db.add_all([
    models.UnionStatus(name="ESTATUS DOS", days=6),
    models.UnionStatus(name="ESTATUS UNO", days=5),
  ])
  await db.flush()

  assert (await client.get("/api/union-statuses?search=dos")).json()["total"] == 1
  assert (await client.get("/api/union-statuses?search=nadie")).json()["total"] == 0


async def test_create_union_status(client: AsyncClient):
  response = await client.post("/api/union-statuses", json={"name": "ESTATUS DOS", "days": 6})
  assert response.status_code == 201
  assert response.json()["name"] == "ESTATUS DOS"
  assert response.json()["days"] == 6
  assert response.json()["is_enabled"] is True


async def test_create_union_status_duplicate_name(client: AsyncClient, db: AsyncSession):
  db.add(models.UnionStatus(name="ESTATUS DOS", days=6))
  await db.flush()

  response = await client.post("/api/union-statuses", json={"name": "ESTATUS DOS", "days": 5})
  assert response.status_code == 409


async def test_update_union_status(client: AsyncClient, db: AsyncSession):
  status = models.UnionStatus(name="ESTATUS DOS", days=6)
  db.add(status)
  await db.flush()

  response = await client.put(
    f"/api/union-statuses/{status.id_union_status}",
    json={"name": "ESTATUS TRES", "days": 5},
  )
  assert response.status_code == 200
  assert response.json()["name"] == "ESTATUS TRES"
  assert response.json()["days"] == 5


async def test_set_union_status_enabled(client: AsyncClient, db: AsyncSession):
  status = models.UnionStatus(name="ESTATUS DOS", days=6)
  db.add(status)
  await db.flush()

  response = await client.patch(
    f"/api/union-statuses/{status.id_union_status}/enabled", json={"is_enabled": False}
  )
  assert response.status_code == 200
  assert response.json()["is_enabled"] is False


async def test_delete_union_status(client: AsyncClient, db: AsyncSession):
  status = models.UnionStatus(name="ESTATUS DOS", days=6)
  db.add(status)
  await db.flush()

  response = await client.delete(f"/api/union-statuses/{status.id_union_status}")
  assert response.status_code == 204
  assert (await client.get("/api/union-statuses?search=ESTATUS")).json()["total"] == 0


async def test_delete_union_status_with_collaborator(client: AsyncClient, db: AsyncSession):
  status = models.UnionStatus(name="ESTATUS DOS", days=6)
  db.add(status)
  await db.flush()
  db.add(models.Collaborator(position_id=1, 
    rut="11111111-1", first_name="Ana", last_name="Pérez", union_status_id=status.id_union_status
  ))
  await db.flush()

  response = await client.delete(f"/api/union-statuses/{status.id_union_status}")
  assert response.status_code == 409


async def test_union_status_not_found(client: AsyncClient):
  assert (await client.put("/api/union-statuses/999", json={"name": "X", "days": 5})).status_code == 404
  assert (await client.delete("/api/union-statuses/999")).status_code == 404
