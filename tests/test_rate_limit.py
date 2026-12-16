from httpx import AsyncClient

from src.api.auth import google_service
from src.core.exceptions import UnauthorizedError
from src.core.limiter import limiter


async def test_google_login_rate_limit(anon_client: AsyncClient, monkeypatch):
  async def fake_verify(_access_token: str):
    raise UnauthorizedError("Token de Google inválido")

  monkeypatch.setattr(google_service, "verify_access_token", fake_verify)

  limiter.enabled = True
  limiter.reset()
  try:
    for _ in range(10):
      response = await anon_client.post("/api/auth/google", json={"access_token": "x" * 10})
      assert response.status_code == 401

    response = await anon_client.post("/api/auth/google", json={"access_token": "x" * 10})
    assert response.status_code == 429
    assert response.json()["type"] == "rate-limit-exceeded"
  finally:
    limiter.enabled = False
    limiter.reset()
