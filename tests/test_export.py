import io
import zipfile

from httpx import AsyncClient


async def test_export_entity_csv(client: AsyncClient):
  response = await client.get("/api/export/union_status")
  assert response.status_code == 200
  assert response.headers["content-type"].startswith("text/csv")
  assert 'attachment; filename="union_status.csv"' in response.headers["content-disposition"]

  text = response.content.decode("utf-8-sig")
  assert text.splitlines()[0].startswith("id_union_status,name")
  assert "No sindicalizado" in text


async def test_export_unknown_entity(client: AsyncClient):
  assert (await client.get("/api/export/nope")).status_code == 404


async def test_export_all_zip(client: AsyncClient):
  response = await client.get("/api/export")
  assert response.status_code == 200
  assert response.headers["content-type"] == "application/zip"

  archive = zipfile.ZipFile(io.BytesIO(response.content))
  assert "union_status.csv" in archive.namelist()
  assert "No sindicalizado" in archive.read("union_status.csv").decode("utf-8-sig")
  assert "postgre_schema.sql" in archive.namelist()
  assert "postgre_seed.sql" in archive.namelist()
