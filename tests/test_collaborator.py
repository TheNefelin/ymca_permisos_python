from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import get_current_user
from src.main import app
from src.models import models


async def _seed_work_place(
  db: AsyncSession,
  area_name: str = "ÁREA UNO",
  name: str = "LUGAR UNO",
  address: str = "CALLE UNO 123, CIUDAD TEST",
) -> models.WorkPlace:
  area = models.Area(name=area_name)
  db.add(area)
  await db.flush()
  work_place = models.WorkPlace(area_id=area.id_area, name=name, address=address)
  db.add(work_place)
  await db.flush()
  return work_place


async def _seed_collaborator(db: AsyncSession, rut: str = "11111111-1") -> models.Collaborator:
  work_place = await _seed_work_place(db)
  collaborator = models.Collaborator(
    rut=rut,
    first_name="Ana",
    last_name="Pérez",
    union_status_id=1,
  )
  collaborator.work_places.append(work_place)
  db.add(collaborator)
  await db.flush()
  return collaborator


async def test_list_collaborators(client: AsyncClient, db: AsyncSession):
  await _seed_collaborator(db)

  response = await client.get("/api/collaborators")
  assert response.status_code == 200

  body = response.json()
  assert body["total"] == 1
  assert body["items"][0]["rut"] == "11111111-1"
  assert body["items"][0]["union_status"]["name"] == "No sindicalizado"
  assert body["items"][0]["work_places"][0]["name"] == "LUGAR UNO"
  assert body["items"][0]["work_places"][0]["area"]["name"] == "ÁREA UNO"


async def test_search_collaborators(client: AsyncClient, db: AsyncSession):
  await _seed_collaborator(db)

  assert (await client.get("/api/collaborators?search=11111111")).json()["total"] == 1
  assert (await client.get("/api/collaborators?search=ana")).json()["total"] == 1
  assert (await client.get("/api/collaborators?search=nadie")).json()["total"] == 0


async def test_filter_collaborators_by_area_and_work_place(client: AsyncClient, db: AsyncSession):
  north = await _seed_work_place(db, area_name="ÁREA NORTE", name="LUGAR UNO")
  south = await _seed_work_place(
    db, area_name="ÁREA SUR", name="LUGAR DOS", address="CALLE SUR 456, CIUDAD TEST"
  )
  in_north = models.Collaborator(rut="11111111-1", first_name="Ana", last_name="Norte", union_status_id=1)
  in_north.work_places.append(north)
  in_south = models.Collaborator(rut="22222222-2", first_name="Luis", last_name="Sur", union_status_id=1)
  in_south.work_places.append(south)
  db.add_all([in_north, in_south])
  await db.flush()

  by_area = (await client.get(f"/api/collaborators?area_id={south.area_id}")).json()
  assert by_area["total"] == 1
  assert by_area["items"][0]["last_name"] == "Sur"

  by_work_place = (await client.get(f"/api/collaborators?work_place_id={north.id_work_place}")).json()
  assert by_work_place["total"] == 1
  assert by_work_place["items"][0]["last_name"] == "Norte"


async def test_get_collaborator_by_id(client: AsyncClient, db: AsyncSession):
  collaborator = await _seed_collaborator(db)

  response = await client.get(f"/api/collaborators/{collaborator.id_collaborator}")
  assert response.status_code == 200
  assert response.json()["rut"] == "11111111-1"


async def test_get_collaborator_not_found(client: AsyncClient):
  response = await client.get("/api/collaborators/999")
  assert response.status_code == 404


async def test_list_union_statuses(client: AsyncClient):
  response = await client.get("/api/collaborators/union-statuses")
  assert response.status_code == 200
  assert [item["name"] for item in response.json()] == ["No sindicalizado", "Sindicalizado"]


async def test_create_collaborator(client: AsyncClient, db: AsyncSession):
  work_place = await _seed_work_place(db)
  response = await client.post("/api/collaborators", json={
    "rut": "22222222-2",
    "first_name": "Luis",
    "last_name": "Gómez",
    "maternal_last_name": "Díaz",
    "union_status_id": 2,
    "work_place_ids": [work_place.id_work_place],
  })
  assert response.status_code == 201

  body = response.json()
  assert body["rut"] == "22222222-2"
  assert body["union_status"]["name"] == "Sindicalizado"
  assert body["work_places"][0]["name"] == "LUGAR UNO"


async def test_create_collaborator_duplicate_rut(client: AsyncClient, db: AsyncSession):
  await _seed_collaborator(db)

  response = await client.post("/api/collaborators", json={
    "rut": "11111111-1",
    "first_name": "Otra",
    "last_name": "Persona",
    "union_status_id": 1,
  })
  assert response.status_code == 409


async def test_create_collaborator_invalid_rut(client: AsyncClient):
  response = await client.post("/api/collaborators", json={
    "rut": "123",
    "first_name": "Luis",
    "last_name": "Gómez",
    "union_status_id": 1,
  })
  assert response.status_code == 400


async def test_create_collaborator_invalid_check_digit(client: AsyncClient):
  response = await client.post("/api/collaborators", json={
    "rut": "12345678-9",
    "first_name": "Luis",
    "last_name": "Gómez",
    "union_status_id": 1,
  })
  assert response.status_code == 400


async def test_create_collaborator_unknown_union_status(client: AsyncClient):
  response = await client.post("/api/collaborators", json={
    "rut": "22222222-2",
    "first_name": "Luis",
    "last_name": "Gómez",
    "union_status_id": 999,
  })
  assert response.status_code == 404


async def test_create_collaborator_unknown_work_place(client: AsyncClient):
  response = await client.post("/api/collaborators", json={
    "rut": "22222222-2",
    "first_name": "Luis",
    "last_name": "Gómez",
    "union_status_id": 1,
    "work_place_ids": [999],
  })
  assert response.status_code == 404


async def test_update_collaborator(client: AsyncClient, db: AsyncSession):
  collaborator = await _seed_collaborator(db)
  work_place = await _seed_work_place(
    db, area_name="ÁREA DOS", name="LUGAR TRES", address="CALLE SIETE 789, CIUDAD TEST"
  )

  response = await client.put(f"/api/collaborators/{collaborator.id_collaborator}", json={
    "rut": "11111111-1",
    "first_name": "Ana María",
    "last_name": "Pérez",
    "maternal_last_name": None,
    "union_status_id": 2,
    "work_place_ids": [work_place.id_work_place],
  })
  assert response.status_code == 200

  body = response.json()
  assert body["first_name"] == "Ana María"
  assert body["union_status"]["days"] == 6
  assert body["work_places"][0]["name"] == "LUGAR TRES"


async def test_delete_collaborator(client: AsyncClient, db: AsyncSession):
  collaborator = await _seed_collaborator(db)

  response = await client.delete(f"/api/collaborators/{collaborator.id_collaborator}")
  assert response.status_code == 204
  assert (await client.get(f"/api/collaborators/{collaborator.id_collaborator}")).status_code == 404


async def test_delete_collaborator_with_user(client: AsyncClient, db: AsyncSession):
  collaborator = await _seed_collaborator(db)
  db.add(models.User(
    email="vinculado@test.com",
    user_role_id=2,
    collaborator_id=collaborator.id_collaborator,
  ))
  await db.flush()

  response = await client.delete(f"/api/collaborators/{collaborator.id_collaborator}")
  assert response.status_code == 409


async def test_import_template(client: AsyncClient):
  response = await client.get("/api/collaborators/import/template")
  assert response.status_code == 200

  content = response.json()["content"]
  # BOM UTF-8 + separador ';': así Excel separa columnas y lee los acentos.
  assert content.startswith("\ufeff")
  assert content.lstrip("\ufeff").splitlines()[0] == (
    "rut;first_name;last_name;maternal_last_name;union_status;work_places"
  )
  assert "Pérez" in content.splitlines()[1]


async def test_import_collaborators(client: AsyncClient, db: AsyncSession):
  existing = await _seed_collaborator(db)
  work_place = existing.work_places[0]

  content = "\n".join([
    "rut,first_name,last_name,maternal_last_name,union_status,work_places",
    f"22222222-2,Luis,Gómez,,No sindicalizado,{work_place.name}",
    "11111111-1,Ana,Actualizada,,Sindicalizado,",
    "33333333-3,Malo,RUT,,No sindicalizado,Lugar inexistente",
  ])

  response = await client.post("/api/collaborators/import", json={"content": content})
  assert response.status_code == 200

  body = response.json()
  assert body["created"] == 1
  assert body["updated"] == 1
  assert len(body["failed"]) == 1
  assert body["failed"][0]["row"] == 4
  assert "Lugar de trabajo" in body["failed"][0]["detail"]

  created = (await client.get("/api/collaborators?search=22222222")).json()["items"][0]
  assert created["work_places"][0]["name"] == work_place.name

  updated = (await client.get(f"/api/collaborators/{existing.id_collaborator}")).json()
  assert updated["first_name"] == "Ana"
  assert updated["last_name"] == "Actualizada"
  assert updated["union_status"]["name"] == "Sindicalizado"


async def test_import_collaborators_with_semicolon_delimiter(client: AsyncClient, db: AsyncSession):
  # El archivo guardado desde Excel (es) viene con ';' y BOM: debe importar igual.
  existing = await _seed_collaborator(db)

  content = "\ufeff" + "\r\n".join([
    "rut;first_name;last_name;maternal_last_name;union_status;work_places",
    f"22222222-2;Luis;Gómez;;No sindicalizado;{existing.work_places[0].name}",
  ])

  response = await client.post("/api/collaborators/import", json={"content": content})
  assert response.status_code == 200
  assert response.json()["created"] == 1


async def test_list_collaborators_scoped_to_user_work_places(client: AsyncClient, db: AsyncSession):
  north = await _seed_work_place(db, area_name="ÁREA NORTE", name="LUGAR NORTE")
  south = await _seed_work_place(
    db, area_name="ÁREA SUR", name="LUGAR SUR", address="CALLE SUR 456, CIUDAD TEST"
  )

  viewer = models.Collaborator(rut="33333333-3", first_name="Dir", last_name="Actor", union_status_id=1)
  viewer.work_places.append(north)
  db.add(viewer)
  await db.flush()

  director_role = await db.get(models.UserRole, 2)
  director = models.User(
    email="director@test.com", user_role=director_role, collaborator_id=viewer.id_collaborator
  )
  in_north = models.Collaborator(rut="11111111-1", first_name="Ana", last_name="Norte", union_status_id=1)
  in_north.work_places.append(north)
  in_south = models.Collaborator(rut="22222222-2", first_name="Luis", last_name="Sur", union_status_id=1)
  in_south.work_places.append(south)
  db.add_all([director, in_north, in_south])
  await db.flush()

  app.dependency_overrides[get_current_user] = lambda: director

  body = (await client.get("/api/collaborators")).json()
  assert {item["rut"] for item in body["items"]} == {"11111111-1", "33333333-3"}


async def test_list_collaborators_scoped_without_collaborator(client: AsyncClient, db: AsyncSession):
  await _seed_collaborator(db)

  director_role = await db.get(models.UserRole, 2)
  director = models.User(email="director@test.com", user_role=director_role)
  db.add(director)
  await db.flush()

  app.dependency_overrides[get_current_user] = lambda: director

  body = (await client.get("/api/collaborators")).json()
  assert body["total"] == 0
