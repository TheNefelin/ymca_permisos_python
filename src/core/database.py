from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from src.core.config import settings

engine = create_async_engine(
  settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
  echo=settings.DEBUG,
  pool_pre_ping=True,
)

# expire_on_commit=False: tras el commit los atributos no se expiran y no se
# dispara SQL extra (o MissingGreenlet en async) al leerlos.
AsyncSessionLocal = async_sessionmaker(
  autoflush=False,
  bind=engine,
  class_=AsyncSession,
  expire_on_commit=False,
)

Base = declarative_base()


async def get_db():
  """Una transacción por request: el commit/rollback vive solo aquí."""
  async with AsyncSessionLocal() as session:
    try:
      yield session
      await session.commit()
    except Exception:
      await session.rollback()
      raise
