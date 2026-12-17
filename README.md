# YMCA Permisos API (Python 3.12 + FastAPI + PostgreSQL)

API de gestión de permisos de YMCA. Este README cubre el entorno, la base de datos (`.sql`) y los tests; el modelo de datos y las decisiones viven en `DEVELOPMENT.md`.

## Requisitos

- Python 3.12.x
- PostgreSQL en ejecución (la base de datos debe existir; el script no la crea)

## 1. Entorno virtual

```sh
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Linux / macOS
```

## 2. Instalar dependencias

Instala el runtime:

```sh
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Para tests (incluye el runtime):

```sh
pip install -r requirements-dev.txt
```

`requirements.txt` es la lista de producción; `requirements-dev.txt` agrega `pytest`, `pytest-asyncio` y `httpx`. El `.venv` de desarrollo puede tener todo instalado, pero al desplegar se instala solo el primero.

### Regenerar los archivos de dependencias

Los `.txt` son locks y los `.in` son la fuente. Con `pip-tools`:

```sh
pip install pip-tools
pip-compile requirements.in --output-file requirements.txt
pip-compile requirements-dev.in --output-file requirements-dev.txt
```

- `requirements.in`: dependencias directas de producción.
- `requirements-dev.in`: `-r requirements.in` + herramientas de test.
- `requirements-dev.txt` incluye el runtime; úsalo solo en desarrollo.

| Paquete | Para qué sirve |
|---|---|
| `asyncpg` | Driver async de PostgreSQL (lo usa SQLAlchemy y `repopulate_db.py`) |
| `python-dotenv` | Carga variables desde `.env` (usado por `repopulate_db.py`) |
| `fastapi` | Framework de la API REST |
| `uvicorn[standard]` | Servidor ASGI para correr FastAPI (`run.py`) |
| `sqlalchemy` | ORM y queries async sobre PostgreSQL |
| `greenlet` | Requerido por SQLAlchemy en modo async |
| `pydantic-settings` | Configuración tipada desde `.env` (`src/core/config.py`) |
| `fastapi-problem` | Manejo centralizado de errores en formato RFC 9457 |
| `rfc9457` | Clases base de errores semánticos (`NotFoundError`, `ConflictError`, …) |
| `pytest` | Runner de la suite de tests |
| `pytest-asyncio` | Ejecuta tests y fixtures async (`asyncio_mode = auto` en `pytest.ini`) |
| `httpx` | Cliente HTTP async usado por los tests de la API |
| `slowapi` | Rate limiting de la API (login y endpoints públicos) |

Si agregas un paquete, actualiza el archivo que corresponda (`requirements.txt` para runtime, `requirements-dev.txt` para test) y reinstala.

## 3. Variables de entorno

Crear `.env` a partir de `.env.example`:

```sh
cp .env.example .env
```

```env
DEBUG=false
DATABASE_URL=postgresql+asyncpg://usuario:password@localhost:5432/ymca_permisos
TEST_DATABASE_URL=postgresql+asyncpg://usuario:password@localhost:5432/ymca_permisos_test
```

## 4. Poblar la base de datos

```sh
python repopulate_db.py            # aplica postgre_schema.sql + postgre_seed.sql sobre DATABASE_URL
python repopulate_db.py --test     # igual, pero sobre TEST_DATABASE_URL
```

El schema es idempotente (`CREATE TABLE IF NOT EXISTS` + drops controlados) y el seed también (`ON CONFLICT DO NOTHING`), así que se puede ejecutar varias veces.

## 5. Tests

```sh
.venv\Scripts\python.exe -m pytest -q
```

- La configuración vive en `pytest.ini` (`asyncio_mode = auto`, `testpaths = tests`).
- Los tests usan `TEST_DATABASE_URL` y solo limpian las tablas `ymca_*`; la BD de test es compartida con otras apps.
- Si hace falta repoblar antes/después: `python repopulate_db.py --test`.
- Requiere `pytest`, `pytest-asyncio` y `httpx` instalados (ver sección 2).

## 6. Producción

- `DEBUG=false` (desactiva `/auth/dev-login`).
- `COOKIE_SECURE=true` con HTTPS (activa cookies `Secure` y HSTS).
- `CORS_ORIGINS` con el dominio real del frontend, nunca `*`.
- Detrás de Vercel/proxy: declarar los proxies confiables para que el rate limit use la IP real del cliente.
