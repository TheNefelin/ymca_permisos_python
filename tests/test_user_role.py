from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def test_list_user_roles(client: AsyncClient):
  response = await client.get("/api/user-roles")
  assert response.status_code == 200
  body = response.json()
  assert body["total"] == 4
  assert len(body["items"]) == 4


async def test_get_user_role_by_id(client: AsyncClient):
  response = await client.get("/api/user-roles/1")
  assert response.status_code == 200
  assert response.json()["name"] == "Administrador/a"


async def test_get_user_role_not_found(client: AsyncClient):
  response = await client.get("/api/user-roles/999")
  assert response.status_code == 404


async def test_create_user_role(client: AsyncClient):
  response = await client.post("/api/user-roles", json={"name": "Gerente"})
  assert response.status_code == 201
  assert response.json()["name"] == "Gerente"


async def test_create_user_role_duplicate(client: AsyncClient):
  response = await client.post("/api/user-roles", json={"name": "Administrador/a"})
  assert response.status_code == 409


async def test_update_user_role(client: AsyncClient):
  response = await client.put("/api/user-roles/2", json={"name": "Director Ejecutivo"})
  assert response.status_code == 200
  assert response.json()["name"] == "Director Ejecutivo"


async def test_update_user_role_not_found(client: AsyncClient):
  response = await client.put("/api/user-roles/999", json={"name": "X"})
  assert response.status_code == 404


async def test_delete_user_role_in_use(client: AsyncClient, db: AsyncSession):
  user = await db.get(models.User, 2)
  user.user_role_id = 2
  await db.flush()

  response = await client.delete("/api/user-roles/2")
  assert response.status_code == 409


async def test_admin_role_cannot_be_renamed(client: AsyncClient):
  response = await client.put("/api/user-roles/1", json={"name": "Admin"})
  assert response.status_code == 400


async def test_admin_role_cannot_be_disabled(client: AsyncClient):
  response = await client.patch("/api/user-roles/1/enabled", json={"is_enabled": False})
  assert response.status_code == 400


async def test_admin_role_cannot_be_deleted(client: AsyncClient):
  response = await client.delete("/api/user-roles/1")
  assert response.status_code == 400


async def test_delete_user_role_free(client: AsyncClient):
  response = await client.delete("/api/user-roles/2")
  assert response.status_code == 204
  assert (await client.get("/api/user-roles/2")).status_code == 404


async def test_set_user_role_enabled(client: AsyncClient):
  response = await client.patch("/api/user-roles/2/enabled", json={"is_enabled": False})
  assert response.status_code == 200
  assert response.json()["is_enabled"] is False