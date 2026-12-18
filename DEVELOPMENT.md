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

- Tests: `.venv\Scripts\python.exe -m pytest -q` (requiere PostgreSQL arriba, vía Docker)
- Repoblar BD de test: `.venv\Scripts\python.exe repopulate_db.py --test`
- Repoblar BD real: `.venv\Scripts\python.exe repopulate_db.py` (hace DROP de las tablas `ymca_*`)

## Decisiones

| Fecha | Estado | Decisión |
|---|---|---|
| 2026-12-16 | Aceptado | Programas → áreas + lugares de trabajo (1:N) con N:N a colaboradores; API `/api/areas` y `/api/work-places` |
| 2026-12-16 | Aceptado | CRUD de áreas y lugares de trabajo con auditoría; el borrado se bloquea si hay dependencias (desactivar en su lugar) |
| 2026-12-16 | Aceptado | El SN del reloj control vive en `ymca_work_places.code` (único, opcional), no en el área |
| 2026-12-16 | Aceptado | El seed del repo usa datos ficticios (áreas, lugares, SN, direcciones y usuarios); los reales viven en `postgre_seed.local.sql` del workspace |
| 2026-12-17 | Aceptado | CRUD del catálogo de estatus sindicales (`/api/union-statuses`); el borrado se bloquea si hay colaboradores (desactivar) |
| 2026-12-17 | Aceptado | Los responses exponen `created_at`/`updated_at` de la entidad, como en roles |
| 2026-12-18 | Aceptado | Permiso = cabecera (estado) + detalle (día/jornada); estados con `is_operational` (lista vs historial) y `counts_toward_limit` (cupo) |
| 2026-12-18 | Aceptado | Una fecha admite 1 día activo entre todas las solicitudes (1 completa o 1 AM + 1 PM); un permiso cerrado no bloquea |
| 2026-12-18 | Aceptado | Cargo como catálogo maestro `ymca_positions` + `position_id` en colaboradores |
| 2026-12-18 | Aceptado | Importación de colaboradores por CSV con claves naturales (nombres) y upsert por RUT |
| 2026-12-18 | Propuesto | Cargo obligatorio: un solo `position_id` por colaborador |
| 2026-12-17 | Aceptado | API de lectura de permisos por colaborador y año (lista paginada + resumen de cupo) |

## Pendientes

- Importación de colaboradores desde Excel real (.xlsx): hoy solo CSV.
- Migrar la BD real al esquema nuevo.
- Scope de colaboradores por rol: Director/Secretario solo ven los de sus lugares de trabajo (propuesto).
- Módulo de Permisos (flujo de aprobación por definir).

## Estado

- [x] Esquema, seed, trigger de días, API y tests del dominio completo (126/126).
- [x] CRUD de estatus sindicales con bloqueo de borrado si hay colaboradores.
- [x] Favicon servido en `/favicon.ico`; agent-baseline 0.8.3.
- **Siguiente paso:** Importación de colaboradores desde Excel.
