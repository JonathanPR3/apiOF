-- Migración: Agregar tabla face_metadata y campos created_at/updated_at a faces
-- Fecha: 2025-11-03

-- 1. Agregar columnas created_at y updated_at a la tabla faces
ALTER TABLE faces
ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- 2. Crear tabla face_metadata
CREATE TABLE face_metadata (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    face_id BIGINT NOT NULL UNIQUE,
    full_name VARCHAR(200) NOT NULL,
    expires_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (face_id) REFERENCES faces(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Crear índice para búsquedas por nombre
CREATE INDEX idx_face_metadata_full_name ON face_metadata(full_name);

-- 4. Crear índice para búsquedas por fecha de expiración
CREATE INDEX idx_face_metadata_expires_at ON face_metadata(expires_at);
