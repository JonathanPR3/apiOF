# Solución Rápida - Error de Camera

## Problema
El modelo `Camera` no tenía todos los campos necesarios (`created_at`, `password`, `rtsp_url`, etc.)

## Solución

### Opción 1: Ejecutar Migración SQL (Recomendado)

```cmd
mysql -u root -p vigilancia < migrations\add_camera_fields_migration.sql
```

Cuando te pida la contraseña, ingresa la contraseña de MySQL.

---

### Opción 2: Desde MySQL Workbench o Cliente

1. Abre MySQL Workbench
2. Conecta a tu base de datos
3. Ejecuta este script:

```sql
USE vigilancia;

-- Agregar campos faltantes
ALTER TABLE cameras
ADD COLUMN rtsp_url VARCHAR(500) NULL AFTER port,
ADD COLUMN password VARCHAR(100) NULL AFTER username,
ADD COLUMN location VARCHAR(200) NULL AFTER password,
ADD COLUMN description VARCHAR(500) NULL AFTER location,
ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP AFTER organization_id;

-- Hacer campos obligatorios NOT NULL
ALTER TABLE cameras
MODIFY COLUMN alias VARCHAR(100) NOT NULL,
MODIFY COLUMN ip_address VARCHAR(50) NOT NULL,
MODIFY COLUMN port INT NOT NULL;

-- Crear índices
CREATE INDEX idx_cameras_org_alias ON cameras(organization_id, alias);
CREATE INDEX idx_cameras_created_at ON cameras(created_at DESC);
```

---

### Opción 3: Desde CMD

```cmd
mysql -u root -p
```

Luego ejecuta:
```sql
USE vigilancia;
source M:\Escritorio\vigilancia-api\migrations\add_camera_fields_migration.sql
```

---

## Verificar que Funcionó

```sql
DESCRIBE cameras;
```

Deberías ver todos estos campos:
- id
- alias
- ip_address
- port
- rtsp_url (NUEVO)
- username
- password (NUEVO)
- location (NUEVO)
- description (NUEVO)
- organization_id
- created_at (NUEVO)

---

## Después de la Migración

1. Reinicia el servidor FastAPI
2. Prueba nuevamente el endpoint `/cameras`
3. Todo debería funcionar correctamente

---

## Si Tienes Datos Existentes

La migración es segura:
- Los nuevos campos son NULL (opcionales)
- Los datos existentes no se pierden
- Solo agrega columnas, no elimina nada
