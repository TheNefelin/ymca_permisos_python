import io
import zipfile
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundError

from . import repository
from .tables import ENTITY_TABLES

# Archivos del proyecto que se incluyen en el ZIP si existen en el despliegue.
PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXTRA_FILES = ("postgre_schema.sql", "postgre_seed.sql")


async def export_entity(db: AsyncSession, entity: str) -> tuple[str, str]:
  if entity not in ENTITY_TABLES:
    raise NotFoundError("Entidad")
  return f"{entity}.csv", await repository.to_csv(db, entity)


async def export_all(db: AsyncSession) -> bytes:
  buffer = io.BytesIO()
  with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
    for entity in ENTITY_TABLES:
      archive.writestr(f"{entity}.csv", (await repository.to_csv(db, entity)).encode("utf-8-sig"))
    for name in EXTRA_FILES:
      path = PROJECT_ROOT / name
      if path.is_file():
        archive.write(path, name)
  return buffer.getvalue()
