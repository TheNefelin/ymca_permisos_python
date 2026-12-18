import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.user import service as user_service
from src.core.exceptions import BadRequestError
from src.models import models


async def test_list_users(client: AsyncClient):
  response = await client.get("/api/users")
  assert response.status_code == 200
  assert response.json()["total"] == 2


async def test_search_users_by_email_name_and_rut(client: AsyncClient, db: AsyncSession):
  collaborator = models.Collaborator(position_id=1, 
    rut="11111111-1", first_name="Ana", last_name="Pérez", union_status_id=1
  )
  db.add(collaborator)
  await db.flush()
  db.add(models.User(email="ana@test.com", user_role_id=4, collaborator_id=collaborator.id_collaborator))
  await db.flush()

  assert (await client.get("/api/users?search=ana@test.com")).json()["total"] == 1
  assert (await client.get("/api/users?search=Ana")).json()["total"] == 1
  assert (await client.get("/api/users?search=11111111")).json()["total"] == 1
  assert (await client.get("/api/users?search=nadie")).json()["total"] == 0


async def test_get_user_by_id(client: AsyncClient):
  response = await client.get("/api/users/1")
  assert response.status_code == 200
  assert response.json()["email"] == "admin@test.com"
  assert response.json()["has_google_identity"] is False


async def test_get_user_not_found(client: AsyncClient):
  response = await client.get("/api/users/999")
  assert response.status_code == 404


async def test_update_email_with_google_sub(client: AsyncClient, db: AsyncSession):
  user = await db.get(models.User, 1)
  user.google_sub = "sub-123"
  await db.flush()

  assert (await client.get("/api/users/1")).json()["has_google_identity"] is True

  response = await client.put("/api/users/1", json={"email": "nuevo@test.com"})
  assert response.status_code == 400


async def test_update_email_without_google_sub(client: AsyncClient):
  response = await client.put("/api/users/2", json={"email": "nuevo@test.com"})
  assert response.status_code == 200
  assert response.json()["email"] == "nuevo@test.com"


async def test_change_role_of_last_admin(client: AsyncClient):
  response = await client.put("/api/users/1", json={"user_role_id": 4})
  assert response.status_code == 400


async def test_deactivate_last_admin(client: AsyncClient):
  response = await client.patch("/api/users/1/enabled", json={"is_enabled": False})
  assert response.status_code == 400


async def test_delete_last_admin(client: AsyncClient):
  response = await client.delete("/api/users/1")
  assert response.status_code == 400


async def test_deactivate_non_admin(client: AsyncClient):
  response = await client.patch("/api/users/2/enabled", json={"is_enabled": False})
  assert response.status_code == 200
  assert response.json()["is_enabled"] is False


async def test_delete_non_admin(client: AsyncClient):
  response = await client.delete("/api/users/2")
  assert response.status_code == 204
  assert (await client.get("/api/users/2")).status_code == 404


async def test_create_user(client: AsyncClient):
  response = await client.post("/api/users", json={"email": "nuevo@test.com", "user_role_id": 2})
  assert response.status_code == 201
  body = response.json()
  assert body["email"] == "nuevo@test.com"
  assert body["user_role"]["name"] == "Director/a"


async def test_create_user_duplicate_email(client: AsyncClient):
  response = await client.post("/api/users", json={"email": "admin@test.com", "user_role_id": 2})
  assert response.status_code == 409


async def test_create_user_unknown_role(client: AsyncClient):
  response = await client.post("/api/users", json={"email": "nuevo@test.com", "user_role_id": 999})
  assert response.status_code == 404


async def test_create_user_unknown_collaborator(client: AsyncClient):
  response = await client.post(
    "/api/users",
    json={"email": "nuevo@test.com", "user_role_id": 2, "collaborator_id": 999},
  )
  assert response.status_code == 404


async def test_last_admin_operation_takes_advisory_lock(db: AsyncSession):
  admin = (
    await db.execute(
      select(models.User)
      .options(selectinload(models.User.user_role))
      .where(models.User.id_user == 1)
    )
  ).scalar_one()

  with pytest.raises(BadRequestError):
    await user_service._ensure_not_last_admin(db, admin)

  locks = await db.execute(
    text("SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' AND pid = pg_backend_pid()")
  )
  assert locks.scalar_one() >= 1