import csv
import io

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .tables import ENTITY_TABLES


async def to_csv(db: AsyncSession, entity: str) -> str:
  table = ENTITY_TABLES[entity]  # lista blanca: no se interpola entrada del usuario
  result = await db.execute(text(f"SELECT * FROM {table} ORDER BY 1"))

  # Separador ';' para Excel (es); el BOM UTF-8 lo pone la ruta/ZIP al codificar.
  buffer = io.StringIO()
  writer = csv.writer(buffer, delimiter=";")
  writer.writerow(result.keys())
  for row in result.all():
    writer.writerow(row)
  return buffer.getvalue()
