import io
import zipfile

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import models


async def test_export_entity_csv(client: AsyncClient, db: AsyncSession):
  db.add(models.Position(name="Cargo A"))
  await db.flush()

  response = await client.get("/api/export/positions")
  assert response.status_code == 200
  assert response.headers["content-type"].startswith("text/csv")
  assert 'attachment; filename="positions.csv"' in response.headers["content-disposition"]

  text = response.content.decode("utf-8-sig")
  assert text.splitlines()[0].startswith("id_position,name")
  assert "Cargo A" in text


async def test_export_unknown_entity(client: AsyncClient):
  assert (await client.get("/api/export/nope")).status_code == 404


async def test_export_all_zip(client: AsyncClient, db: AsyncSession):
  db.add(models.Position(name="Cargo A"))
  await db.flush()

  response = await client.get("/api/export")
  assert response.status_code == 200
  assert response.headers["content-type"] == "application/zip"

  archive = zipfile.ZipFile(io.BytesIO(response.content))
  assert "positions.csv" in archive.namelist()
  assert "Cargo A" in archive.read("positions.csv").decode("utf-8-sig")
  assert "postgre_schema.sql" in archive.namelist()
  assert "postgre_seed.sql" in archive.namelist()
