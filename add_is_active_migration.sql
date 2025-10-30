-- Migración: Agregar campo is_active a organizations
-- Fecha: 2025-10-29

USE vigilancia_db;

-- Agregar columna is_active (1 = activa, 0 = desactivada)
ALTER TABLE organizations
ADD COLUMN is_active TINYINT NOT NULL DEFAULT 1;

-- Actualizar todas las organizaciones existentes como activas
UPDATE organizations SET is_active = 1;

-- Verificar cambio
SELECT id, name, is_active FROM organizations;
