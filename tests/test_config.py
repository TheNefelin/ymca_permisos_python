from httpx import AsyncClient

from src.core.config import settings


async def test_public_config(anon_client: AsyncClient, monkeypatch):
  monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "client-id")

  response = await anon_client.get("/api/config")
  assert response.status_code == 200
  assert response.json() == {"google_client_id": "client-id"}
