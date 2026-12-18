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
  (E'Área A', TRUE),
  (E'Área B', TRUE),
  (E'Área C', TRUE),
  (E'Área D', TRUE)
ON CONFLICT DO NOTHING;

-- Work places. Datos ficticios para el repo público: los reales viven en
-- postgre_seed.local.sql del workspace.
INSERT INTO ymca_work_places (area_id, name, code, address, is_enabled)
SELECT a.id_area, x.name, x.code, x.address, TRUE
FROM (VALUES
  (E'Área A', E'Lugar de Trabajo 01', E'SN-0001', E'Dirección Ficticia 101, Ciudad de Ejemplo'),
  (E'Área B', E'Lugar de Trabajo 02', E'SN-0002', E'Dirección Ficticia 102, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 03', E'SN-0003', E'Dirección Ficticia 103, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 04', E'SN-0004', E'Dirección Ficticia 104, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 05', E'SN-0005', E'Dirección Ficticia 105, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 06', E'SN-0006', E'Dirección Ficticia 106, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 07', E'SN-0007', E'Dirección Ficticia 107, Ciudad de Ejemplo'),
  (E'Área D', E'Lugar de Trabajo 08', E'SN-0008', E'Dirección Ficticia 108, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 09', E'SN-0009', E'Dirección Ficticia 109, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 10', E'SN-0010', E'Dirección Ficticia 110, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 11', E'SN-0011', E'Dirección Ficticia 111, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 12', E'SN-0012', E'Dirección Ficticia 112, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 13', E'SN-0013', E'Dirección Ficticia 113, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 14', E'SN-0014', E'Dirección Ficticia 114, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 15', E'SN-0015', E'Dirección Ficticia 115, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 16', E'SN-0016', E'Dirección Ficticia 116, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 17', E'SN-0017', E'Dirección Ficticia 117, Ciudad de Ejemplo'),
  (E'Área C', E'Lugar de Trabajo 18', E'SN-0018', E'Dirección Ficticia 118, Ciudad de Ejemplo'),
  (E'Área B', E'Lugar de Trabajo 19', E'SN-0019', E'Dirección Ficticia 119, Ciudad de Ejemplo'),
  (E'Área B', E'Lugar de Trabajo 20', E'SN-0020', E'Dirección Ficticia 120, Ciudad de Ejemplo'),
  (E'Área B', E'Lugar de Trabajo 21', E'SN-0021', E'Dirección Ficticia 121, Ciudad de Ejemplo'),
  (E'Área A', E'Lugar de Trabajo 22', E'SN-0022', E'Dirección Ficticia 122, Ciudad de Ejemplo')
) AS x(area_name, name, code, address)
JOIN ymca_areas a ON a.name = x.area_name
ON CONFLICT DO NOTHING;

-- Union status (days = días de permiso por periodo)
INSERT INTO ymca_union_status (id_union_status, name, days, is_enabled) VALUES
  (1, E'No sindicalizado', 5, TRUE),
  (2, E'Sindicalizado', 6, TRUE)
ON CONFLICT DO NOTHING;

-- Positions (cargos del colaborador)
INSERT INTO ymca_positions (id_position, name, is_enabled) VALUES
  (1, E'Administrador/a', TRUE),
  (2, E'Director/a', TRUE),
  (3, E'Secretario/a Administrativo', TRUE),
  (4, E'Colaborador/a', TRUE),
  (5, E'Jefe de Área', TRUE)
ON CONFLICT DO NOTHING;

SELECT setval('ymca_positions_id_position_seq', (SELECT COALESCE(MAX(id_position), 0) FROM ymca_positions));

-- Collaborators
INSERT INTO ymca_collaborators (rut, first_name, last_name, maternal_last_name, union_status_id, position_id)
SELECT x.rut, x.first_name, x.last_name, x.maternal_last_name, u.id_union_status, p.id_position
FROM (VALUES
  (E'19866024-8', E'Gon', E'Freecss', E'Hunt', E'Sindicalizado', E'Jefe de Área'),
  (E'10620223-0', E'Killua', E'Zoldyck', E'Lightning', E'No sindicalizado', E'Colaborador/a'),
  (E'12158480-8', E'Luffy', E'Monkey', E'D.', E'No sindicalizado', E'Colaborador/a'),
  (E'26026717-5', E'Zoro', E'Roronoa', E'Moss', E'Sindicalizado', E'Colaborador/a'),
  (E'11883910-2', E'Naruto', E'Uzumaki', E'Whirlpool', E'Sindicalizado', E'Colaborador/a'),
  (E'17075310-0', E'Sasuke', E'Uchiha', E'Fan', E'No sindicalizado', E'Colaborador/a'),
  (E'23244500-9', E'Goku', E'Son', E'Kame', E'No sindicalizado', E'Colaborador/a'),
  (E'13154104-K', E'Vegeta', E'Saiyan', E'Prince', E'Sindicalizado', E'Colaborador/a'),
  (E'11075745-K', E'Levi', E'Ackerman', E'Titan', E'Sindicalizado', E'Colaborador/a'),
  (E'16418275-4', E'Mikasa', E'Ackerman', E'Scarf', E'No sindicalizado', E'Colaborador/a'),
  (E'13468605-7', E'Sakura', E'Haruno', E'Spring', E'Sindicalizado', E'Colaborador/a'),
  (E'12952451-0', E'Kurapika', E'Kurta', E'Scarlet', E'Sindicalizado', E'Colaborador/a'),
  (E'15303905-4', E'Biscuit', E'Krueger', E'Star', E'Sindicalizado', E'Colaborador/a'),
  (E'10999883-4', E'Alphonse', E'Elric', E'Armor', E'No sindicalizado', E'Colaborador/a'),
  (E'26841570-K', E'Edward', E'Elric', E'Steel', E'Sindicalizado', E'Colaborador/a'),
  (E'24206344-9', E'Satoru', E'Gojo', E'Limitless', E'Sindicalizado', E'Colaborador/a'),
  (E'15031971-4', E'Hisoka', E'Morow', E'Bungee', E'No sindicalizado', E'Colaborador/a'),
  (E'19074688-7', E'Nami', E'Belle', E'Orange', E'No sindicalizado', E'Colaborador/a'),
  (E'24060376-4', E'Bulma', E'Brief', E'Capsule', E'No sindicalizado', E'Colaborador/a'),
  (E'12961630-K', E'Leorio', E'Paladiknight', E'Medic', E'Sindicalizado', E'Colaborador/a'),
  (E'12345678-5', E'Admin', E'YMCA', NULL, E'No sindicalizado', E'Administrador/a'),
  (E'11111111-1', E'Director', E'YMCA', NULL, E'No sindicalizado', E'Director/a'),
  (E'22222222-2', E'Secretario', E'YMCA', NULL, E'No sindicalizado', E'Secretario/a Administrativo'),
  (E'33333333-3', E'Colaborador', E'YMCA', NULL, E'No sindicalizado', E'Colaborador/a')
) AS x(rut, first_name, last_name, maternal_last_name, union_status_name, position_name)
JOIN ymca_union_status u ON u.name = x.union_status_name
JOIN ymca_positions p ON p.name = x.position_name
ON CONFLICT (rut) DO NOTHING;

-- Collaborator - Work places (N:N). Membresías ficticias para probar el N:N;
-- las últimas 5 filas son membresías extra.
INSERT INTO ymca_collaborator_work_places (collaborator_id, work_place_id)
SELECT c.id_collaborator, w.id_work_place
FROM (VALUES
  (E'19866024-8', E'Lugar de Trabajo 22'),
  (E'10620223-0', E'Lugar de Trabajo 22'),
  (E'12158480-8', E'Lugar de Trabajo 22'),
  (E'26026717-5', E'Lugar de Trabajo 22'),
  (E'11883910-2', E'Lugar de Trabajo 22'),
  (E'17075310-0', E'Lugar de Trabajo 22'),
  (E'23244500-9', E'Lugar de Trabajo 22'),
  (E'13154104-K', E'Lugar de Trabajo 22'),
  (E'11075745-K', E'Lugar de Trabajo 22'),
  (E'16418275-4', E'Lugar de Trabajo 22'),
  (E'13468605-7', E'Lugar de Trabajo 02'),
  (E'12952451-0', E'Lugar de Trabajo 02'),
  (E'15303905-4', E'Lugar de Trabajo 02'),
  (E'10999883-4', E'Lugar de Trabajo 02'),
  (E'26841570-K', E'Lugar de Trabajo 22'),
  (E'24206344-9', E'Lugar de Trabajo 22'),
  (E'15031971-4', E'Lugar de Trabajo 22'),
  (E'19074688-7', E'Lugar de Trabajo 22'),
  (E'24060376-4', E'Lugar de Trabajo 22'),
  (E'12961630-K', E'Lugar de Trabajo 04'),
  (E'19866024-8', E'Lugar de Trabajo 22'),
  (E'10620223-0', E'Lugar de Trabajo 22'),
  (E'13468605-7', E'Lugar de Trabajo 04'),
  (E'10999883-4', E'Lugar de Trabajo 09'),
  (E'24206344-9', E'Lugar de Trabajo 02')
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
INSERT INTO ymca_permission_statuses (id_permission_status, name, counts_toward_limit, is_operational, is_enabled) VALUES
  (1, E'Solicitado', FALSE, TRUE, TRUE),
  (2, E'Concedido', TRUE, TRUE, TRUE),
  (3, E'Modificado', FALSE, FALSE, TRUE),
  (4, E'Cancelado', FALSE, FALSE, TRUE)
ON CONFLICT DO NOTHING;

-- Permissions: cabecera (solicitud) + detalle (día/jornada). El trigger valida el
-- máximo de días concedidos por año según estatus sindical.
INSERT INTO ymca_permissions (id_permission, collaborator_id, permission_status_id)
SELECT x.id_permission, c.id_collaborator, x.permission_status_id
FROM (VALUES
  (1, E'11883910-2', 2),
  (2, E'10620223-0', 2),
  (3, E'24060376-4', 2),
  (4, E'12952451-0', 2),
  (5, E'26841570-K', 2),
  (6, E'11075745-K', 2),
  (7, E'12158480-8', 2),
  (8, E'16418275-4', 4),
  (9, E'26841570-K', 2),
  (10, E'15303905-4', 2),
  (11, E'26841570-K', 2),
  (12, E'10620223-0', 2),
  (13, E'11883910-2', 2),
  (14, E'15303905-4', 2),
  (15, E'19866024-8', 1),
  (16, E'19866024-8', 2),
  (17, E'19866024-8', 4),
  (18, E'19866024-8', 1),
  (19, E'19866024-8', 2),
  (20, E'19866024-8', 4),
  (21, E'19866024-8', 1),
  (22, E'19866024-8', 2),
  (23, E'19866024-8', 4)
) AS x(id_permission, rut, permission_status_id)
JOIN ymca_collaborators c ON c.rut = x.rut
ON CONFLICT DO NOTHING;

INSERT INTO ymca_permission_details (permission_id, collaborator_id, permission_date, permission_period_id)
SELECT p.id_permission, p.collaborator_id, x.permission_date, x.permission_period_id
FROM (VALUES
  (1, DATE '2026-09-12', 2),
  (2, DATE '2026-02-13', 3),
  (3, DATE '2026-06-14', 2),
  (4, DATE '2026-09-16', 3),
  (5, DATE '2026-02-09', 1),
  (6, DATE '2026-09-04', 3),
  (7, DATE '2026-02-05', 3),
  (8, DATE '2026-10-27', 3),
  (9, DATE '2026-05-30', 3),
  (10, DATE '2026-07-01', 1),
  (11, DATE '2026-07-05', 1),
  (12, DATE '2026-04-26', 2),
  (13, DATE '2026-05-11', 2),
  (14, DATE '2026-09-16', 1),
  (15, DATE '2024-03-05', 1),
  (16, DATE '2024-06-10', 2),
  (17, DATE '2024-11-20', 1),
  (18, DATE '2025-02-11', 2),
  (19, DATE '2025-04-22', 1),
  (20, DATE '2025-09-07', 2),
  (21, DATE '2026-01-14', 3),
  (22, DATE '2026-03-03', 2),
  (23, DATE '2026-07-28', 3)
) AS x(permission_id, permission_date, permission_period_id)
JOIN ymca_permissions p ON p.id_permission = x.permission_id
ON CONFLICT DO NOTHING;

SELECT setval('ymca_permissions_id_permission_seq', (SELECT COALESCE(MAX(id_permission), 0) + 1 FROM ymca_permissions), false);
SELECT setval('ymca_permission_details_id_permission_detail_seq', (SELECT COALESCE(MAX(id_permission_detail), 0) + 1 FROM ymca_permission_details), false);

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
