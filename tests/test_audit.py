from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def _last_entry(db: AsyncSession) -> models.AuditLog:
  result = await db.execute(select(models.AuditLog).order_by(models.AuditLog.id_audit.desc()))
  entry = result.scalars().first()
  assert entry is not None
  return entry


async def test_update_user_role_writes_audit(client: AsyncClient, db: AsyncSession):
  response = await client.put("/api/user-roles/2", json={"name": "Director Ejecutivo"})
  assert response.status_code == 200

  entry = await _last_entry(db)
  assert entry.action == "UPDATE"
  assert entry.entity == "user_role"
  assert entry.entity_id == 2
  assert entry.actor_email == "admin@test.com"
  assert entry.old_values == {"name": "Director/a", "is_enabled": True}
  assert entry.new_values == {"name": "Director Ejecutivo", "is_enabled": True}
  assert entry.request_id


async def test_delete_user_role_writes_audit(client: AsyncClient, db: AsyncSession):
  response = await client.delete("/api/user-roles/2")
  assert response.status_code == 204

  entry = await _last_entry(db)
  assert entry.action == "DELETE"
  assert entry.entity == "user_role"
  assert entry.entity_id == 2
  assert entry.old_values == {"name": "Director/a", "is_enabled": True}
  assert entry.new_values is None


async def test_update_user_writes_audit(client: AsyncClient, db: AsyncSession):
  response = await client.put("/api/users/2", json={"email": "nuevo@test.com"})
  assert response.status_code == 200

  entry = await _last_entry(db)
  assert entry.action == "UPDATE"
  assert entry.entity == "user"
  assert entry.entity_id == 2
  assert entry.actor_email == "admin@test.com"
  assert entry.old_values["email"] == "colaborador@test.com"
  assert entry.new_values["email"] == "nuevo@test.com"


async def test_create_user_writes_audit(client: AsyncClient, db: AsyncSession):
  response = await client.post("/api/users", json={"email": "nuevo@test.com", "user_role_id": 2})
  assert response.status_code == 201

  entry = await _last_entry(db)
  assert entry.action == "CREATE"
  assert entry.entity == "user"
  assert entry.actor_email == "admin@test.com"
  assert entry.new_values["email"] == "nuevo@test.com"
