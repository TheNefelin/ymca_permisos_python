import socket

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from src.core.config import settings
from src.core.database import get_db
from src.core.security import get_current_user
from src.core.security import verify_csrf
from src.main import app
from src.models import models
from src.core.limiter import limiter

# El rate limit comparte cuota entre tests; se reactiva solo en el test dedicado.
limiter.enabled = False

# Solo las tablas de ESTE proyecto (prefijo ymca_ de postgre_schema.sql).
# La BD de test es compartida con otras apps: el aislamiento lo da esta lista.
TEST_TABLES = [
  "ymca_audit_log", "ymca_sessions", "ymca_users", "ymca_user_roles", "ymca_permission_details",
  "ymca_permissions", "ymca_permission_statuses", "ymca_permission_periods",
  "ymca_collaborator_work_places", "ymca_collaborators", "ymca_union_status",
  "ymca_positions", "ymca_work_places", "ymca_areas",
]


def _resolve_host(host: str) -> set:
  try:
    return {info[4][0] for info in socket.getaddrinfo(host, None)}
  except OSError:
    return {host}


def _plain(url: str):
  return make_url(url.replace("postgresql+asyncpg://", "postgresql://", 1))


if not settings.TEST_DATABASE_URL:
  raise RuntimeError("TEST_DATABASE_URL no está definida en .env")

_test = _plain(settings.TEST_DATABASE_URL)
_dev = _plain(settings.DATABASE_URL)
if not _test.database or not _test.database.endswith(("_test", "_testing")) or _test.database == "postgres":
  raise RuntimeError(
    f"TEST_DATABASE_URL debe apuntar a una BD dedicada (nombre terminado en '_test' o '_testing'), no '{_test.database}'."
  )
if _resolve_host(_test.host or "") & _resolve_host(_dev.host or "") and (_test.port, _test.database) == (_dev.port, _dev.database):
  # En desarrollo ambas apuntan a la BD de test compartida; cualquier otro nombre compartido se rechaza.
  if _test.database != "db_testing":
    raise RuntimeError(
      f"TEST_DATABASE_URL apunta al MISMO destino que DATABASE_URL ('{_test.database}'); solo se permite la BD de test compartida 'db_testing'."
    )

engine = create_async_engine(settings.TEST_DATABASE_URL, poolclass=NullPool)
TestingSessionLocal = async_sessionmaker(
  autoflush=False, bind=engine, class_=AsyncSession, expire_on_commit=False
)


async def _clean_tables(session: AsyncSession) -> None:
  await session.execute(text(f"TRUNCATE {', '.join(TEST_TABLES)} RESTART IDENTITY CASCADE"))
  await session.commit()


async def _seed_minimum(session: AsyncSession) -> None:
  admin_role = models.UserRole(id_user_role=1, name="Administrador/a")
  session.add_all([
    models.Position(id_position=1, name="Cargo base"),
    models.UnionStatus(id_union_status=1, name="No sindicalizado", days=5),
    models.UnionStatus(id_union_status=2, name="Sindicalizado", days=6),
    admin_role,
    models.UserRole(id_user_role=2, name="Director/a"),
    models.UserRole(id_user_role=3, name="Secretario/a"),
    models.UserRole(id_user_role=4, name="Colaborador/a"),
    models.User(id_user=1, email="admin@test.com", user_role=admin_role),
    models.User(id_user=2, email="colaborador@test.com", user_role_id=4),
  ])
  await session.flush()
  # Las PKs explícitas no avanzan las secuencias de identidad.
  for table, column in (
    ("ymca_user_roles", "id_user_role"),
    ("ymca_union_status", "id_union_status"),
    ("ymca_positions", "id_position"),
    ("ymca_users", "id_user"),
  ):
    await session.execute(text(f"SELECT setval('{table}_{column}_seq', (SELECT MAX({column}) FROM {table}))"))


@pytest.fixture
async def db():
  async with TestingSessionLocal() as session:
    await _clean_tables(session)
    await _seed_minimum(session)
    await session.commit()
    yield session
    await session.rollback()


@pytest.fixture
async def admin_user(db) -> models.User:
  admin = await db.get(models.User, 1)
  assert admin is not None
  return admin


@pytest.fixture
async def client(db, admin_user):
  async def override_get_db():
    yield db

  def override_current_user():
    return admin_user

  app.dependency_overrides[get_db] = override_get_db
  app.dependency_overrides[get_current_user] = override_current_user
  app.dependency_overrides[verify_csrf] = lambda: None
  async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
    yield ac
  app.dependency_overrides.clear()


@pytest.fixture
async def anon_client(db):
  """Cliente sin usuario autenticado, para probar rutas protegidas."""
  async def override_get_db():
    yield db

  app.dependency_overrides[get_db] = override_get_db
  async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
    yield ac
  app.dependency_overrides.clear()