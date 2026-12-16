# Desarrollo del proyecto

> Memoria local de `ymca_permisos_python`. Lo transversal del workspace vive en el `DEVELOPMENT.md` de la raíz.

## Mapa del proyecto

| Área | Dónde mirar | Cuándo |
|---|---|---|
| Entrada | `src/main.py` | routers, middleware, CORS y rate limit |
| API | `src/api/<recurso>/{routes,service,repository}.py` | endpoints y reglas de negocio |
| Modelos | `src/models/models.py` | tablas SQLAlchemy |
| DTOs | `src/schemas/dtos.py` | contratos de request/response |
| Núcleo | `src/core/` | config, BD, seguridad, sesiones, auditoría y errores |
| Esquema y seed | `postgre_schema.sql`, `postgre_seed.sql` | fuente de verdad de la BD |
| Tests | `tests/` | pytest contra la BD de test |

## Comandos

- Tests: `.venv\Scripts\python.exe -m pytest -q`
- Repoblar BD de test: `.venv\Scripts\python.exe repopulate_db.py --test`
- Repoblar BD real: `.venv\Scripts\python.exe repopulate_db.py` (hace DROP de las tablas `ymca_*`)

## Decisiones

| Fecha | Estado | Decisión |
|---|---|---|
| 2026-12-16 | Aceptado | Programas → áreas + lugares de trabajo (1:N) con N:N a colaboradores; API `/api/areas` y `/api/work-places` |
| 2026-12-16 | Aceptado | CRUD de áreas y lugares de trabajo con auditoría; el borrado se bloquea si hay dependencias (desactivar en su lugar) |
| 2026-12-16 | Aceptado | El SN del reloj control vive en `ymca_work_places.code` (único, opcional), no en el área |

## Pendientes

- Importación de colaboradores desde Excel.
- Los datos reales de centros viven fuera del repo (`postgre_seed.local.sql`).
- Migrar la BD real al esquema nuevo.
- Filtro de colaboradores por área (`area_id` en `/api/collaborators`).

## Estado

- [ ] ...
- **Siguiente paso:** ...
