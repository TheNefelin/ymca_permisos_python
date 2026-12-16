from datetime import datetime, timedelta, timezone

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.auth import google_service
from src.api.auth.google_service import GoogleIdentity
from src.models import models


async def test_get_me(client: AsyncClient):
  response = await client.get("/api/auth/me")
  assert response.status_code == 200
  assert response.json()["email"] == "admin@test.com"


async def test_logout(client: AsyncClient):
  response = await client.post("/api/auth/logout")
  assert response.status_code == 204


async def test_login_unknown_email(client: AsyncClient, monkeypatch):
  async def fake_verify(_access_token: str) -> GoogleIdentity:
    return GoogleIdentity(email="nadie@test.com", sub="sub-nadie")

  monkeypatch.setattr(google_service, "verify_access_token", fake_verify)

  response = await client.post("/api/auth/google", json={"access_token": "x" * 10})
  assert response.status_code == 401


async def test_login_disabled_user(client: AsyncClient, db: AsyncSession, monkeypatch):
  user = await db.get(models.User, 2)
  user.is_enabled = False
  await db.flush()

  async def fake_verify(_access_token: str) -> GoogleIdentity:
    return GoogleIdentity(email="colaborador@test.com", sub="sub-colaborador")

  monkeypatch.setattr(google_service, "verify_access_token", fake_verify)

  response = await client.post("/api/auth/google", json={"access_token": "x" * 10})
  assert response.status_code == 401


async def test_login_registered_email_sets_session_cookies(client: AsyncClient, monkeypatch):
  async def fake_verify(_access_token: str) -> GoogleIdentity:
    return GoogleIdentity(email="admin@test.com", sub="sub-admin", picture=None)

  monkeypatch.setattr(google_service, "verify_access_token", fake_verify)

  response = await client.post("/api/auth/google", json={"access_token": "x" * 10})
  assert response.status_code == 200
  assert response.json()["email"] == "admin@test.com"
  assert "ymca_session" in response.cookies
  assert "ymca_csrf" in response.cookies

  logout = await client.post("/api/auth/logout")
  assert logout.status_code == 204


async def test_login_cleans_expired_sessions(client: AsyncClient, db: AsyncSession, monkeypatch):
  db.add(models.Session(
    user_id=1,
    token_hash="x" * 64,
    expires_at=datetime.now(tz=timezone.utc) - timedelta(minutes=1),
  ))
  await db.flush()

  async def fake_verify(_access_token: str) -> GoogleIdentity:
    return GoogleIdentity(email="admin@test.com", sub="sub-admin")

  monkeypatch.setattr(google_service, "verify_access_token", fake_verify)

  response = await client.post("/api/auth/google", json={"access_token": "x" * 10})
  assert response.status_code == 200

  remaining = (
    await db.execute(select(func.count(models.Session.id_session)).where(models.Session.user_id == 1))
  ).scalar_one()
  assert remaining == 1


async def test_logout_requires_csrf(anon_client: AsyncClient):
  anon_client.cookies.set("ymca_csrf", "abc")

  response = await anon_client.post("/api/auth/logout")
  assert response.status_code == 403

  response = await anon_client.post("/api/auth/logout", headers={"X-CSRF-Token": "abc"})
  assert response.status_code == 204
