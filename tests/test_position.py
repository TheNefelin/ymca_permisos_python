from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def test_list_positions(client: AsyncClient, db: AsyncSession):
  db.add_all([
    models.Position(name="Cargo B"),
    models.Position(name="Cargo A"),
  ])
  await db.flush()

  response = await client.get("/api/positions")
  assert response.status_code == 200

  body = response.json()
  assert body["total"] == 3
  assert {item["name"] for item in body["items"]} == {"Cargo A", "Cargo B", "Cargo base"}


async def test_search_positions(client: AsyncClient, db: AsyncSession):
  db.add_all([
    models.Position(name="Secretario/a Administrativo"),
    models.Position(name="Director/a"),
  ])
  await db.flush()

  assert (await client.get("/api/positions?search=admin")).json()["total"] == 1
  assert (await client.get("/api/positions?search=nadie")).json()["total"] == 0


async def test_create_position(client: AsyncClient):
  response = await client.post("/api/positions", json={"name": "Cargo C"})
  assert response.status_code == 201
  assert response.json()["name"] == "Cargo C"
  assert response.json()["is_enabled"] is True


async def test_create_position_duplicate(client: AsyncClient, db: AsyncSession):
  db.add(models.Position(name="Cargo C"))
  await db.flush()

  assert (await client.post("/api/positions", json={"name": "Cargo C"})).status_code == 409


async def test_update_position(client: AsyncClient, db: AsyncSession):
  position = models.Position(name="Cargo C")
  db.add(position)
  await db.flush()

  response = await client.put(f"/api/positions/{position.id_position}", json={"name": "Cargo D"})
  assert response.status_code == 200
  assert response.json()["name"] == "Cargo D"


async def test_set_position_enabled(client: AsyncClient, db: AsyncSession):
  position = models.Position(name="Cargo C")
  db.add(position)
  await db.flush()

  response = await client.patch(
    f"/api/positions/{position.id_position}/enabled", json={"is_enabled": False}
  )
  assert response.status_code == 200
  assert response.json()["is_enabled"] is False


async def test_delete_position(client: AsyncClient, db: AsyncSession):
  position = models.Position(name="Cargo C")
  db.add(position)
  await db.flush()

  assert (await client.delete(f"/api/positions/{position.id_position}")).status_code == 204
  assert (await client.get("/api/positions")).json()["total"] == 1


async def test_delete_position_with_collaborator(client: AsyncClient, db: AsyncSession):
  position = models.Position(name="Cargo C")
  db.add(position)
  await db.flush()
  db.add(models.Collaborator(
    rut="11111111-1", first_name="Ana", last_name="Pérez",
    union_status_id=1, position_id=position.id_position,
  ))
  await db.flush()

  assert (await client.delete(f"/api/positions/{position.id_position}")).status_code == 409


async def test_position_not_found(client: AsyncClient):
  assert (await client.put("/api/positions/999", json={"name": "X"})).status_code == 404
  assert (await client.delete("/api/positions/999")).status_code == 404
