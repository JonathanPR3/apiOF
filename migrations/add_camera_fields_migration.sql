-- Migración para agregar campos faltantes a la tabla cameras
-- Fecha: 2025-11-02
-- Descripción: Agrega campos para gestión completa de cámaras RTSP
-- Compatible con MySQL 5.7+

USE vigilancia;

-- Agregar campos faltantes a la tabla cameras (uno por uno para compatibilidad)
-- Si la columna ya existe, dará error pero no afectará las demás

-- Agregar rtsp_url
ALTER TABLE cameras ADD COLUMN rtsp_url VARCHAR(500) NULL AFTER port;

-- Agregar password
ALTER TABLE cameras ADD COLUMN password VARCHAR(100) NULL AFTER username;

-- Agregar location
ALTER TABLE cameras ADD COLUMN location VARCHAR(200) NULL AFTER password;

-- Agregar description
ALTER TABLE cameras ADD COLUMN description VARCHAR(500) NULL AFTER location;

-- Agregar created_at
ALTER TABLE cameras ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP AFTER organization_id;

-- Hacer que los campos obligatorios no sean NULL
ALTER TABLE cameras MODIFY COLUMN alias VARCHAR(100) NOT NULL;
ALTER TABLE cameras MODIFY COLUMN ip_address VARCHAR(50) NOT NULL;
ALTER TABLE cameras MODIFY COLUMN port INT NOT NULL;

-- Crear índice para búsquedas por alias dentro de organización
-- Verificar primero si existe
SET @exist := (SELECT COUNT(*) FROM information_schema.statistics
               WHERE table_schema = 'vigilancia'
               AND table_name = 'cameras'
               AND index_name = 'idx_cameras_org_alias');
SET @sqlstmt := IF(@exist > 0, 'SELECT ''Index already exists'' AS msg',
                'CREATE INDEX idx_cameras_org_alias ON cameras(organization_id, alias)');
PREPARE st FROM @sqlstmt;
EXECUTE st;
DEALLOCATE PREPARE st;

-- Crear índice para created_at (ordenamiento)
SET @exist := (SELECT COUNT(*) FROM information_schema.statistics
               WHERE table_schema = 'vigilancia'
               AND table_name = 'cameras'
               AND index_name = 'idx_cameras_created_at');
SET @sqlstmt := IF(@exist > 0, 'SELECT ''Index already exists'' AS msg',
                'CREATE INDEX idx_cameras_created_at ON cameras(created_at DESC)');
PREPARE st FROM @sqlstmt;
EXECUTE st;
DEALLOCATE PREPARE st;

-- Verificar la estructura actualizada
DESCRIBE cameras;

SELECT 'Migracion de campos de cameras completada exitosamente' AS status;
