-- ========================================
-- Migración: Extender tabla incidents para detección de comportamientos
-- ========================================
-- Este script agrega campos adicionales a la tabla incidents
-- para soportar el sistema de detección de comportamientos delictivos

USE vigilancia_db;

-- Agregar columnas para tipos de comportamiento
ALTER TABLE incidents
ADD COLUMN incident_type ENUM(
    'forzado_cerradura',
    'agresion_puerta',
    'escalado_ventana',
    'arrojamiento_objetos',
    'vista_prolongada',
    'otro'
) DEFAULT 'otro' AFTER organization_id;

-- Agregar columna de severidad
ALTER TABLE incidents
ADD COLUMN severity ENUM('baja', 'media', 'alta', 'critica') DEFAULT 'media' AFTER incident_type;

-- Agregar columna para snapshot/imagen del incidente
ALTER TABLE incidents
ADD COLUMN s3_image_url VARCHAR(500) NULL AFTER s3_video_url;

-- Agregar columnas para datos de detección
ALTER TABLE incidents
ADD COLUMN detected_objects TEXT NULL COMMENT 'JSON con objetos detectados por YOLO' AFTER confidence;

ALTER TABLE incidents
ADD COLUMN pose_data TEXT NULL COMMENT 'JSON con datos de pose detectados' AFTER detected_objects;

-- Agregar campos para reconocimiento/revisión del incidente
ALTER TABLE incidents
ADD COLUMN is_acknowledged TINYINT(1) DEFAULT 0 COMMENT '0=no revisado, 1=revisado' AFTER pose_data;

ALTER TABLE incidents
ADD COLUMN acknowledged_by_user_id BIGINT NULL AFTER is_acknowledged;

ALTER TABLE incidents
ADD COLUMN acknowledged_at TIMESTAMP NULL AFTER acknowledged_by_user_id;

-- Agregar clave foránea para acknowledged_by_user_id
ALTER TABLE incidents
ADD CONSTRAINT fk_incidents_acknowledged_by
FOREIGN KEY (acknowledged_by_user_id) REFERENCES users(id) ON DELETE SET NULL;

-- Crear índices para mejorar rendimiento
CREATE INDEX idx_incidents_type ON incidents(incident_type);
CREATE INDEX idx_incidents_severity ON incidents(severity);
CREATE INDEX idx_incidents_timestamp ON incidents(timestamp);
CREATE INDEX idx_incidents_acknowledged ON incidents(is_acknowledged);

-- Verificar cambios
DESCRIBE incidents;

-- Estadísticas de la tabla
SELECT
    COUNT(*) as total_incidents,
    COUNT(CASE WHEN is_acknowledged = 1 THEN 1 END) as acknowledged,
    COUNT(CASE WHEN is_acknowledged = 0 THEN 1 END) as pending
FROM incidents;

-- Información
SELECT 'Migración completada exitosamente' as status;
SELECT 'Tabla incidents extendida con campos de detección' as message;
