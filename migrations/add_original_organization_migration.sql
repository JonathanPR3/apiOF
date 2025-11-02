-- Migración: Agregar campos is_active y original_organization_id
-- Fecha: 2025-10-29

USE vigilancia_db;

-- 1. Agregar columna is_active a organizations
ALTER TABLE organizations
ADD COLUMN is_active TINYINT NOT NULL DEFAULT 1
COMMENT '1 = activa, 0 = desactivada';

-- 2. Actualizar todas las organizaciones existentes como activas
UPDATE organizations SET is_active = 1;

-- 3. Agregar columna original_organization_id a users
ALTER TABLE users
ADD COLUMN original_organization_id BIGINT NULL
COMMENT 'Organización original cuando el usuario era ADMIN';

-- 4. Agregar foreign key constraint
ALTER TABLE users
ADD CONSTRAINT fk_users_original_organization
FOREIGN KEY (original_organization_id)
REFERENCES organizations(id)
ON DELETE SET NULL;

-- 5. Verificar cambios
SELECT 'Organizations:' as tabla;
SELECT id, name, is_active FROM organizations LIMIT 5;

SELECT 'Users:' as tabla;
SELECT id, name, email, role, organization_id, original_organization_id FROM users LIMIT 5;

SELECT 'Cambios aplicados correctamente!' as status;
