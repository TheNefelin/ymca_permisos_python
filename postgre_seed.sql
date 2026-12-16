-- ============================================================
-- ymca_permisos — Seed de datos ficticios (personajes de anime)
-- ============================================================

-- Verificación rápida (descomentar para revisar los datos cargados):
-- SELECT * FROM ymca_areas;
-- SELECT * FROM ymca_work_places;
-- SELECT * FROM ymca_union_status;
-- SELECT * FROM ymca_collaborators;
-- SELECT * FROM ymca_collaborator_work_places;
-- SELECT * FROM ymca_permission_periods;
-- SELECT * FROM ymca_permission_statuses;
-- SELECT * FROM ymca_permissions;
-- SELECT * FROM ymca_user_roles;
-- SELECT * FROM ymca_users;

BEGIN;

-- Areas (agrupan los lugares de trabajo). Datos ficticios.
INSERT INTO ymca_areas (name, is_enabled) VALUES
  (E'ÁREA A', TRUE),
  (E'ÁREA B', TRUE),
  (E'ÁREA C', TRUE),
  (E'ÁREA D', TRUE)
ON CONFLICT DO NOTHING;

-- Work places. Datos ficticios para el repo público: los reales viven en
-- postgre_seed.local.sql del workspace.
INSERT INTO ymca_work_places (area_id, name, code, address, is_enabled)
SELECT a.id_area, x.name, x.code, x.address, TRUE
FROM (VALUES
  (E'ÁREA A', E'LUGAR DE TRABAJO 01', E'SN-0001', E'DIRECCIÓN FICTICIA 101, CIUDAD DE EJEMPLO'),
  (E'ÁREA B', E'LUGAR DE TRABAJO 02', E'SN-0002', E'DIRECCIÓN FICTICIA 102, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 03', E'SN-0003', E'DIRECCIÓN FICTICIA 103, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 04', E'SN-0004', E'DIRECCIÓN FICTICIA 104, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 05', E'SN-0005', E'DIRECCIÓN FICTICIA 105, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 06', E'SN-0006', E'DIRECCIÓN FICTICIA 106, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 07', E'SN-0007', E'DIRECCIÓN FICTICIA 107, CIUDAD DE EJEMPLO'),
  (E'ÁREA D', E'LUGAR DE TRABAJO 08', E'SN-0008', E'DIRECCIÓN FICTICIA 108, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 09', E'SN-0009', E'DIRECCIÓN FICTICIA 109, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 10', E'SN-0010', E'DIRECCIÓN FICTICIA 110, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 11', E'SN-0011', E'DIRECCIÓN FICTICIA 111, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 12', E'SN-0012', E'DIRECCIÓN FICTICIA 112, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 13', E'SN-0013', E'DIRECCIÓN FICTICIA 113, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 14', E'SN-0014', E'DIRECCIÓN FICTICIA 114, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 15', E'SN-0015', E'DIRECCIÓN FICTICIA 115, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 16', E'SN-0016', E'DIRECCIÓN FICTICIA 116, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 17', E'SN-0017', E'DIRECCIÓN FICTICIA 117, CIUDAD DE EJEMPLO'),
  (E'ÁREA C', E'LUGAR DE TRABAJO 18', E'SN-0018', E'DIRECCIÓN FICTICIA 118, CIUDAD DE EJEMPLO'),
  (E'ÁREA B', E'LUGAR DE TRABAJO 19', E'SN-0019', E'DIRECCIÓN FICTICIA 119, CIUDAD DE EJEMPLO'),
  (E'ÁREA B', E'LUGAR DE TRABAJO 20', E'SN-0020', E'DIRECCIÓN FICTICIA 120, CIUDAD DE EJEMPLO'),
  (E'ÁREA B', E'LUGAR DE TRABAJO 21', E'SN-0021', E'DIRECCIÓN FICTICIA 121, CIUDAD DE EJEMPLO'),
  (E'ÁREA A', E'LUGAR DE TRABAJO 22', E'SN-0022', E'DIRECCIÓN FICTICIA 122, CIUDAD DE EJEMPLO')
) AS x(area_name, name, code, address)
JOIN ymca_areas a ON a.name = x.area_name
ON CONFLICT DO NOTHING;

-- Union status (days = días de permiso por periodo)
INSERT INTO ymca_union_status (id_union_status, name, days, is_enabled) VALUES
  (1, E'No sindicalizado', 5, TRUE),
  (2, E'Sindicalizado', 6, TRUE)
ON CONFLICT DO NOTHING;

-- Collaborators
INSERT INTO ymca_collaborators (rut, first_name, last_name, maternal_last_name, union_status_id)
SELECT x.rut, x.first_name, x.last_name, x.maternal_last_name, u.id_union_status
FROM (VALUES
  (E'19866024-8', E'Gon', E'Freecss', E'Hunt', E'Sindicalizado'),
  (E'10620223-0', E'Killua', E'Zoldyck', E'Lightning', E'No sindicalizado'),
  (E'12158480-8', E'Luffy', E'Monkey', E'D.', E'No sindicalizado'),
  (E'26026717-5', E'Zoro', E'Roronoa', E'Moss', E'Sindicalizado'),
  (E'11883910-2', E'Naruto', E'Uzumaki', E'Whirlpool', E'Sindicalizado'),
  (E'17075310-0', E'Sasuke', E'Uchiha', E'Fan', E'No sindicalizado'),
  (E'23244500-9', E'Goku', E'Son', E'Kame', E'No sindicalizado'),
  (E'13154104-K', E'Vegeta', E'Saiyan', E'Prince', E'Sindicalizado'),
  (E'11075745-K', E'Levi', E'Ackerman', E'Titan', E'Sindicalizado'),
  (E'16418275-4', E'Mikasa', E'Ackerman', E'Scarf', E'No sindicalizado'),
  (E'13468605-7', E'Sakura', E'Haruno', E'Spring', E'Sindicalizado'),
  (E'12952451-0', E'Kurapika', E'Kurta', E'Scarlet', E'Sindicalizado'),
  (E'15303905-4', E'Biscuit', E'Krueger', E'Star', E'Sindicalizado'),
  (E'10999883-4', E'Alphonse', E'Elric', E'Armor', E'No sindicalizado'),
  (E'26841570-K', E'Edward', E'Elric', E'Steel', E'Sindicalizado'),
  (E'24206344-9', E'Satoru', E'Gojo', E'Limitless', E'Sindicalizado'),
  (E'15031971-4', E'Hisoka', E'Morow', E'Bungee', E'No sindicalizado'),
  (E'19074688-7', E'Nami', E'Belle', E'Orange', E'No sindicalizado'),
  (E'24060376-4', E'Bulma', E'Brief', E'Capsule', E'No sindicalizado'),
  (E'12961630-K', E'Leorio', E'Paladiknight', E'Medic', E'Sindicalizado'),
  -- Cuentas de ejemplo con correos ficticios (example.com no entrega correo).
  (E'12345678-5', E'Admin', E'YMCA', NULL, E'No sindicalizado'),
  (E'11111111-1', E'Director', E'YMCA', NULL, E'No sindicalizado'),
  (E'22222222-2', E'Secretario', E'YMCA', NULL, E'No sindicalizado'),
  (E'33333333-3', E'Colaborador', E'YMCA', NULL, E'No sindicalizado')
) AS x(rut, first_name, last_name, maternal_last_name, union_status_name)
JOIN ymca_union_status u ON u.name = x.union_status_name
ON CONFLICT (rut) DO NOTHING;

-- Collaborator - Work places (N:N). Membresías ficticias para probar el N:N;
-- las últimas 5 filas son membresías extra.
INSERT INTO ymca_collaborator_work_places (collaborator_id, work_place_id)
SELECT c.id_collaborator, w.id_work_place
FROM (VALUES
  (E'19866024-8', E'LUGAR DE TRABAJO 22'),
  (E'10620223-0', E'LUGAR DE TRABAJO 22'),
  (E'12158480-8', E'LUGAR DE TRABAJO 22'),
  (E'26026717-5', E'LUGAR DE TRABAJO 22'),
  (E'11883910-2', E'LUGAR DE TRABAJO 22'),
  (E'17075310-0', E'LUGAR DE TRABAJO 22'),
  (E'23244500-9', E'LUGAR DE TRABAJO 22'),
  (E'13154104-K', E'LUGAR DE TRABAJO 22'),
  (E'11075745-K', E'LUGAR DE TRABAJO 22'),
  (E'16418275-4', E'LUGAR DE TRABAJO 22'),
  (E'13468605-7', E'LUGAR DE TRABAJO 02'),
  (E'12952451-0', E'LUGAR DE TRABAJO 02'),
  (E'15303905-4', E'LUGAR DE TRABAJO 02'),
  (E'10999883-4', E'LUGAR DE TRABAJO 02'),
  (E'26841570-K', E'LUGAR DE TRABAJO 22'),
  (E'24206344-9', E'LUGAR DE TRABAJO 22'),
  (E'15031971-4', E'LUGAR DE TRABAJO 22'),
  (E'19074688-7', E'LUGAR DE TRABAJO 22'),
  (E'24060376-4', E'LUGAR DE TRABAJO 22'),
  (E'12961630-K', E'LUGAR DE TRABAJO 04'),
  (E'19866024-8', E'LUGAR DE TRABAJO 22'),
  (E'10620223-0', E'LUGAR DE TRABAJO 22'),
  (E'13468605-7', E'LUGAR DE TRABAJO 04'),
  (E'10999883-4', E'LUGAR DE TRABAJO 09'),
  (E'24206344-9', E'LUGAR DE TRABAJO 02')
) AS x(rut, work_place_name)
JOIN ymca_collaborators c ON c.rut = x.rut
JOIN ymca_work_places w ON w.name = x.work_place_name
ON CONFLICT DO NOTHING;

-- Permission periods (value = fracción de día que descuenta)
INSERT INTO ymca_permission_periods (id_permission_period, name, value, is_enabled) VALUES
  (1, E'Jornada completa', 1.0, TRUE),
  (2, E'Medio día AM', 0.5, TRUE),
  (3, E'Medio día PM', 0.5, TRUE)
ON CONFLICT DO NOTHING;

-- Permission statuses
INSERT INTO ymca_permission_statuses (id_permission_status, name, counts_toward_limit, is_enabled) VALUES
  (1, E'Solicitado', FALSE, TRUE),
  (2, E'Concedido', TRUE, TRUE),
  (3, E'Modificado', FALSE, TRUE),
  (4, E'Cancelado', FALSE, TRUE)
ON CONFLICT DO NOTHING;

-- Permissions (el trigger valida el máximo de días según estatus sindical)
INSERT INTO ymca_permissions (collaborator_id, permission_date, permission_period_id, permission_status_id)
SELECT c.id_collaborator, x.permission_date, x.permission_period_id, x.permission_status_id
FROM (VALUES
  (E'11883910-2', DATE '2026-09-12', 2, 2),
  (E'10620223-0', DATE '2026-02-13', 3, 2),
  (E'24060376-4', DATE '2026-06-14', 2, 2),
  (E'12952451-0', DATE '2026-09-16', 3, 2),
  (E'26841570-K', DATE '2026-02-09', 1, 2),
  (E'11075745-K', DATE '2026-09-04', 3, 2),
  (E'12158480-8', DATE '2026-02-05', 3, 2),
  (E'16418275-4', DATE '2026-10-27', 3, 4),
  (E'26841570-K', DATE '2026-05-30', 3, 2),
  (E'15303905-4', DATE '2026-07-01', 1, 2),
  (E'26841570-K', DATE '2026-07-05', 1, 2),
  (E'12961630-K', DATE '2026-03-05', 2, 3),
  (E'10620223-0', DATE '2026-04-26', 2, 2),
  (E'11883910-2', DATE '2026-05-11', 2, 2),
  (E'15303905-4', DATE '2026-09-16', 1, 2)
) AS x(rut, permission_date, permission_period_id, permission_status_id)
JOIN ymca_collaborators c ON c.rut = x.rut
ON CONFLICT DO NOTHING;

-- User roles
INSERT INTO ymca_user_roles (id_user_role, name, is_enabled) VALUES
  (1, E'Administrador/a', TRUE),
  (2, E'Director/a', TRUE),
  (3, E'Secretario/a', TRUE),
  (4, E'Colaborador/a', TRUE)
ON CONFLICT DO NOTHING;

-- Users (login con Google: email + sub; sin contraseña local)
-- Solo cuentas con correo real accesible; google_sub se completa en el primer login.
INSERT INTO ymca_users (collaborator_id, email, google_sub, user_role_id)
SELECT c.id_collaborator, x.email, x.google_sub, r.id_user_role
FROM (VALUES
  (E'12345678-5', E'admin@example.com', NULL, E'Administrador/a'),
  (E'11111111-1', E'director@example.com', NULL, E'Director/a'),
  (E'22222222-2', E'secretario@example.com', NULL, E'Secretario/a'),
  (E'33333333-3', E'colaborador@example.com', NULL, E'Colaborador/a')
) AS x(rut, email, google_sub, role_name)
JOIN ymca_collaborators c ON c.rut = x.rut
JOIN ymca_user_roles r ON r.name = x.role_name
ON CONFLICT DO NOTHING;

-- Sequences
SELECT setval('ymca_areas_id_area_seq', (SELECT COALESCE(MAX(id_area), 0) FROM ymca_areas));
SELECT setval('ymca_work_places_id_work_place_seq', (SELECT COALESCE(MAX(id_work_place), 0) FROM ymca_work_places));
SELECT setval('ymca_union_status_id_union_status_seq', (SELECT COALESCE(MAX(id_union_status), 0) FROM ymca_union_status));
SELECT setval('ymca_collaborators_id_collaborator_seq', (SELECT COALESCE(MAX(id_collaborator), 0) FROM ymca_collaborators));
SELECT setval('ymca_user_roles_id_user_role_seq', (SELECT COALESCE(MAX(id_user_role), 0) FROM ymca_user_roles));
SELECT setval('ymca_users_id_user_seq', (SELECT COALESCE(MAX(id_user), 0) FROM ymca_users));
SELECT setval('ymca_permission_periods_id_permission_period_seq', (SELECT COALESCE(MAX(id_permission_period), 0) FROM ymca_permission_periods));
SELECT setval('ymca_permission_statuses_id_permission_status_seq', (SELECT COALESCE(MAX(id_permission_status), 0) FROM ymca_permission_statuses));
SELECT setval('ymca_permissions_id_permission_seq', (SELECT COALESCE(MAX(id_permission), 0) FROM ymca_permissions));

COMMIT;
