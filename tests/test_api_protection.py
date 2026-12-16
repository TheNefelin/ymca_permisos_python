from httpx import AsyncClient


async def test_collaborators_require_session(anon_client: AsyncClient):
  response = await anon_client.get("/api/collaborators")
  assert response.status_code == 401


async def test_work_places_require_session(anon_client: AsyncClient):
  response = await anon_client.get("/api/work-places")
  assert response.status_code == 401


async def test_areas_require_session(anon_client: AsyncClient):
  response = await anon_client.get("/api/areas")
  assert response.status_code == 401


async def test_config_is_public(anon_client: AsyncClient):
  response = await anon_client.get("/api/config")
  assert response.status_code == 200


async def test_favicon_is_public(anon_client: AsyncClient):
  response = await anon_client.get("/favicon.ico")
  assert response.status_code == 200
  assert response.headers["content-type"].startswith("image/")


async def test_collaborators_available_with_session(client: AsyncClient):
  response = await client.get("/api/collaborators")
  assert response.status_code == 200


async def test_work_places_available_with_session(client: AsyncClient):
  response = await client.get("/api/work-places")
  assert response.status_code == 200


async def test_security_headers(anon_client: AsyncClient):
  response = await anon_client.get("/api/config")
  assert response.headers["X-Content-Type-Options"] == "nosniff"
  assert response.headers["X-Frame-Options"] == "DENY"
  assert response.headers["Referrer-Policy"] == "no-referrer"
  assert response.headers["Content-Security-Policy"] == "frame-ancestors 'none'"


async def test_openapi_documents_session_cookie(anon_client: AsyncClient):
  response = await anon_client.get("/openapi.json")
  assert response.status_code == 200

  spec = response.json()
  assert "SessionCookie" in spec["components"]["securitySchemes"]
  assert spec["paths"]["/api/users"]["get"]["security"]
