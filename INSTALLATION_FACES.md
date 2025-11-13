# Instalación del Módulo de Gestión de Rostros Faciales

## Paso 1: Instalar Dependencias

```bash
# Instalar todas las dependencias desde requirements.txt
pip install -r requirements.txt
```

**Nota**: La instalación de DeepFace y TensorFlow puede tardar varios minutos.

---

## Paso 2: Configurar Variables de Entorno

1. Copiar el archivo `.env.example` a `.env`:
```bash
cp .env.example .env
```

2. Editar `.env` y configurar las credenciales de AWS S3:

```env
# AWS S3 Configuration
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
AWS_REGION=us-east-1
S3_BUCKET_NAME=mi-bucket-vigilancia
```

**Importante**: Si no tienes AWS S3 configurado, el sistema funcionará pero las imágenes no se subirán a S3.

---

## Paso 3: Ejecutar Migración de Base de Datos

### Opción A: Desde MySQL CLI

```bash
mysql -u root -p vigilancia_db < migrations/add_face_metadata_and_timestamps.sql
```

### Opción B: Desde MySQL Workbench

1. Abrir MySQL Workbench
2. Conectar a la base de datos `vigilancia_db`
3. Abrir el archivo `migrations/add_face_metadata_and_timestamps.sql`
4. Ejecutar el script completo

### Opción C: Ejecutar comandos manualmente

```sql
USE vigilancia_db;

-- 1. Agregar columnas a faces
ALTER TABLE faces
ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- 2. Crear tabla face_metadata
CREATE TABLE face_metadata (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    face_id BIGINT NOT NULL UNIQUE,
    full_name VARCHAR(200) NOT NULL,
    identification VARCHAR(100) NULL,
    notes TEXT NULL,
    access_level ENUM('visitor', 'contractor', 'vip') NULL,
    expires_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (face_id) REFERENCES faces(id) ON DELETE CASCADE
);

-- 3. Crear índices
CREATE INDEX idx_face_metadata_full_name ON face_metadata(full_name);
CREATE INDEX idx_face_metadata_access_level ON face_metadata(access_level);
CREATE INDEX idx_face_metadata_expires_at ON face_metadata(expires_at);
```

---

## Paso 4: Verificar Instalación

### 4.1 Iniciar servidor

```bash
cd M:\Escritorio\vigilancia-api
uvicorn app.main:app --reload
```

### 4.2 Verificar health endpoint

```bash
curl http://localhost:8000/health
```

**Respuesta esperada**:
```json
{
  "status": "healthy",
  "version": "3.0.0",
  "database": "MySQL",
  "websocket_connections": 0,
  "features": ["cameras", "faces", "detection", "notifications", "websockets"]
}
```

### 4.3 Verificar documentación

Abrir en navegador: http://localhost:8000/docs

Deberías ver los siguientes endpoints nuevos:
- POST `/api/v1/faces`
- GET `/api/v1/faces`
- GET `/api/v1/faces/{face_id}`
- PUT `/api/v1/faces/{face_id}`
- DELETE `/api/v1/faces/{face_id}`
- POST `/api/v1/faces/recognize`
- POST `/api/v1/faces/{face_id}/link-user`
- POST `/api/v1/faces/{face_id}/unlink-user`
- GET `/api/v1/faces/users/{user_id}/face`

---

## Paso 5: Probar Funcionalidad

### 5.1 Obtener token de autenticación

```bash
# Registrar usuario
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "password": "password123"
  }'

# Login para obtener token
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test@example.com&password=password123"
```

**Guardar el token** de la respuesta.

### 5.2 Crear primer rostro

```bash
curl -X POST http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -F "image=@test_face.jpg" \
  -F "full_name=Test Face" \
  -F "access_level=visitor"
```

### 5.3 Listar rostros

```bash
curl http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TU_TOKEN_AQUI"
```

### 5.4 Reconocer rostro

```bash
curl -X POST http://localhost:8000/api/v1/faces/recognize \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -F "image=@test_face.jpg" \
  -F "threshold=0.4"
```

---

## Troubleshooting

### Error: "No module named 'deepface'"

**Solución**:
```bash
pip install deepface
```

### Error: "Could not find a version that satisfies the requirement tensorflow"

**Causa**: Conflicto con versiones de Python

**Solución**:
```bash
# Para Python 3.11+
pip install tf-keras
pip install deepface --no-deps
pip install opencv-python pillow numpy
```

### Error: "Cliente S3 no inicializado"

**Causa**: Variables de AWS no configuradas

**Solución**: El sistema funcionará sin S3, pero las imágenes no se guardarán. Para producción, configura AWS S3.

### Error: "Table 'vigilancia_db.face_metadata' doesn't exist"

**Causa**: Migración no ejecutada

**Solución**: Ejecutar el script de migración del Paso 3.

### Error: "No se detectó ningún rostro en la imagen"

**Causa**: Imagen no contiene rostro detectable

**Solución**:
- Usar imagen con rostro frontal claro
- Buena iluminación
- Resolución mínima 224x224 pixels

---

## Configuración Avanzada

### Configurar Bucket S3

1. Crear bucket en AWS S3
2. Configurar política de acceso público (opcional):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "PublicReadGetObject",
      "Effect": "Allow",
      "Principal": "*",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::tu-bucket-name/*"
    }
  ]
}
```

3. Configurar CORS (opcional):

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
    "AllowedOrigins": ["*"],
    "ExposeHeaders": ["ETag"]
  }
]
```

### Ajustar Threshold de Reconocimiento

Editar `app/services/recognition_service.py`:

```python
# Threshold más estricto (menos falsos positivos)
threshold = 0.3

# Threshold más permisivo (más matches)
threshold = 0.5
```

### Ajustar Threshold de Duplicados

Editar `app/services/face_service.py`:

```python
# En el método create_face
duplicate_id = recognition_service.is_duplicate(
    db, embedding, organization_id, threshold=0.15  # Ajustar aquí
)
```

---

## Próximos Pasos

1. Leer la documentación completa en `FACES_MODULE_README.md`
2. Probar todos los endpoints desde Swagger UI (`/docs`)
3. Integrar con tu frontend
4. Configurar AWS S3 para producción

---

## Soporte

Si encuentras problemas durante la instalación:
1. Revisar logs del servidor
2. Verificar configuración de `.env`
3. Verificar que la migración se ejecutó correctamente

**Versión**: 1.0.0
**Fecha**: 2025-11-03
