-- Migración: Sistema de permisos de acceso a cámaras por usuario
-- Fecha: 2025-11-02
-- Descripción: Permite a los ADMIN asignar acceso granular a cámaras específicas para cada usuario

USE vigilancia;

-- Crear tabla de permisos de cámaras por usuario
CREATE TABLE IF NOT EXISTS user_camera_permissions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT NOT NULL COMMENT 'Usuario que tiene el permiso',
    camera_id BIGINT NOT NULL COMMENT 'Cámara a la que tiene acceso',
    granted_by BIGINT NOT NULL COMMENT 'Admin que otorgó el permiso',
    granted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT 'Fecha de asignación del permiso',

    -- Constraint único: un usuario no puede tener múltiples permisos para la misma cámara
    UNIQUE KEY unique_user_camera (user_id, camera_id),

    -- Foreign keys con cascade delete
    CONSTRAINT fk_permission_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_permission_camera FOREIGN KEY (camera_id)
        REFERENCES cameras(id) ON DELETE CASCADE,
    CONSTRAINT fk_permission_granted_by FOREIGN KEY (granted_by)
        REFERENCES users(id) ON DELETE CASCADE,

    -- Índices para mejorar consultas
    INDEX idx_user_permissions (user_id),
    INDEX idx_camera_permissions (camera_id),
    INDEX idx_granted_by (granted_by)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Permisos granulares de acceso a cámaras por usuario';

-- Confirmar creación
SELECT 'Tabla user_camera_permissions creada correctamente' AS status;
