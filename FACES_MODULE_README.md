# Módulo de Gestión de Rostros Faciales

## Descripción General

Este módulo implementa un sistema completo de gestión y reconocimiento facial para la API de Vigilancia, permitiendo registrar, reconocer y administrar rostros de usuarios y visitantes con arquitectura multi-tenant.

## Características Principales

✅ **Doble tipo de rostros**:
- Rostros de usuarios registrados en la aplicación
- Rostros de personas NO registradas (visitantes, contratistas, VIP)

✅ **Reconocimiento facial** con DeepFace (Facenet512)

✅ **Almacenamiento en S3** de imágenes

✅ **Multi-tenancy estricto** por organización

✅ **Detección de duplicados** automática

✅ **Sistema de metadata** para rostros sin usuario

---

## Instalación

### 1. Instalar dependencias adicionales

```bash
pip install deepface scipy boto3 pillow
```

### 2. Ejecutar migración SQL

```bash
mysql -u root -p vigilancia_db < migrations/add_face_metadata_and_timestamps.sql
```

O ejecutar manualmente el script en MySQL Workbench.

### 3. Configurar variables de entorno

Agregar en `.env`:

```env
# AWS S3 Configuration
AWS_ACCESS_KEY_ID=tu_access_key_aqui
AWS_SECRET_ACCESS_KEY=tu_secret_key_aqui
AWS_REGION=us-east-1
S3_BUCKET_NAME=tu-bucket-name
```

### 4. Verificar instalación

```bash
# Iniciar servidor
uvicorn app.main:app --reload

# Verificar health
curl http://localhost:8000/health
```

---

## Arquitectura

### Modelos de Base de Datos

#### `faces`
```sql
CREATE TABLE faces (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    organization_id BIGINT NOT NULL,
    user_id BIGINT NULL,  -- NULL = rostro sin usuario
    s3_image_url VARCHAR(500),
    embedding TEXT,  -- JSON array [512 floats]
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

#### `face_metadata`
```sql
CREATE TABLE face_metadata (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    face_id BIGINT NOT NULL UNIQUE,
    full_name VARCHAR(200) NOT NULL,
    identification VARCHAR(100),
    notes TEXT,
    access_level ENUM('visitor', 'contractor', 'vip'),
    expires_at DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### Servicios

1. **embedding_service.py** - Extracción de embeddings con DeepFace
2. **s3_service.py** - Gestión de archivos en AWS S3
3. **recognition_service.py** - Reconocimiento facial por similitud coseno
4. **face_service.py** - Lógica de negocio CRUD

---

## API Endpoints

### Base URL: `/api/v1/faces`

### 1. POST `/api/v1/faces`
**Registrar nuevo rostro**

```bash
curl -X POST http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@foto.jpg" \
  -F "user_id=25"
```

**Request (multipart/form-data):**
- `image`: File (required)
- `user_id`: int (opcional)
- `full_name`: str (obligatorio si user_id es null)
- `identification`: str (opcional)
- `notes`: str (opcional)
- `access_level`: enum (visitor, contractor, vip)
- `expires_at`: date (opcional)

**Response 201:**
```json
{
  "id": 45,
  "organization_id": 5,
  "user_id": null,
  "type": "non_user",
  "s3_image_url": "https://bucket.s3.amazonaws.com/...",
  "created_at": "2025-11-03T10:30:00Z"
}
```

---

### 2. GET `/api/v1/faces`
**Listar rostros**

```bash
curl http://localhost:8000/api/v1/faces?type=all&page=1&limit=20 \
  -H "Authorization: Bearer TOKEN"
```

**Query params:**
- `type`: "all" | "users" | "non_users" (default: "all")
- `search`: string (búsqueda en nombres)
- `page`: int (default: 1)
- `limit`: int (default: 20)

**Response 200:**
```json
{
  "total": 150,
  "page": 1,
  "limit": 20,
  "data": [
    {
      "id": 1,
      "type": "registered_user",
      "display_name": "Jonathan García Pérez",
      "user_id": 25,
      "email": "jonathan@example.com",
      "role": "USER",
      "s3_image_url": "https://...",
      "created_at": "2025-11-01T08:00:00Z"
    },
    {
      "id": 2,
      "type": "non_user",
      "display_name": "María López",
      "user_id": null,
      "access_level": "visitor",
      "notes": "Visita semanal",
      "s3_image_url": "https://...",
      "created_at": "2025-11-02T14:30:00Z"
    }
  ]
}
```

---

### 3. GET `/api/v1/faces/{face_id}`
**Obtener detalle de rostro**

```bash
curl http://localhost:8000/api/v1/faces/1 \
  -H "Authorization: Bearer TOKEN"
```

---

### 4. PUT `/api/v1/faces/{face_id}`
**Actualizar rostro**

```bash
curl -X PUT http://localhost:8000/api/v1/faces/2 \
  -H "Authorization: Bearer TOKEN" \
  -F "full_name=María López Actualizado" \
  -F "notes=Nuevo contrato hasta diciembre"
```

---

### 5. DELETE `/api/v1/faces/{face_id}`
**Eliminar rostro**

```bash
curl -X DELETE http://localhost:8000/api/v1/faces/2 \
  -H "Authorization: Bearer TOKEN"
```

**Response 204:** No content

---

### 6. POST `/api/v1/faces/recognize`
**Reconocimiento facial**

```bash
curl -X POST http://localhost:8000/api/v1/faces/recognize \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@foto_desconocida.jpg" \
  -F "threshold=0.4" \
  -F "top_n=1"
```

**Request:**
- `image`: File
- `threshold`: float (0-1, default: 0.4)
- `top_n`: int (1-10, default: 1)

**Response 200 (match encontrado):**
```json
{
  "match_found": true,
  "confidence": 0.92,
  "face": {
    "id": 1,
    "type": "registered_user",
    "user": {
      "id": 25,
      "name": "Jonathan",
      "last_name": "García",
      "email": "jonathan@example.com",
      "role": "USER"
    }
  }
}
```

**Response 200 (sin match):**
```json
{
  "match_found": false,
  "message": "No se encontró coincidencia"
}
```

---

### 7. POST `/api/v1/faces/{face_id}/link-user`
**Vincular rostro a usuario**

```bash
curl -X POST http://localhost:8000/api/v1/faces/2/link-user \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 25}'
```

**Validaciones:**
- Face debe tener `user_id = NULL`
- User debe pertenecer a la misma organización
- Elimina `face_metadata` después de vincular

---

### 8. POST `/api/v1/faces/{face_id}/unlink-user`
**Desvincular rostro de usuario**

```bash
curl -X POST http://localhost:8000/api/v1/faces/1/unlink-user \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "María López",
    "notes": "Ex-empleado, ahora visitante"
  }'
```

**Proceso:**
- Cambia `user_id` a NULL
- Crea registro en `face_metadata`

---

### 9. GET `/api/v1/faces/users/{user_id}/face`
**Obtener rostro de un usuario**

```bash
curl http://localhost:8000/api/v1/faces/users/25/face \
  -H "Authorization: Bearer TOKEN"
```

---

## Reglas de Negocio

### 1. Dos tipos de rostros

- **`faces.user_id NOT NULL`**: Rostro de usuario registrado
- **`faces.user_id IS NULL`**: Rostro de persona NO registrada (metadata obligatoria)

### 2. Multi-tenancy estricto

- Todas las operaciones filtran por `organization_id` del usuario autenticado
- Un usuario solo puede ver/modificar rostros de su organización
- Nunca permitir acceso cross-organization

### 3. Metadata obligatoria para non-users

- Si `user_id` es NULL, debe existir registro en `face_metadata` con `full_name`

### 4. Embeddings

- Usar modelo **Facenet512** de DeepFace
- Serializar como JSON array en columna `text`
- Formato: `[0.123, -0.456, 0.789, ...]` (512 dimensiones)

### 5. Detección de duplicados

- Al crear/actualizar rostro, verificar que no exista uno muy similar (threshold < 0.15)
- Retornar error 409 si se encuentra duplicado

### 6. Reconocimiento

- Usar distancia coseno para comparar embeddings
- Threshold por defecto: 0.4
- Confidence = 1 - distance

---

## Ejemplos de Uso

### Caso 1: Registrar rostro de usuario existente

```python
import requests

url = "http://localhost:8000/api/v1/faces"
headers = {"Authorization": "Bearer YOUR_TOKEN"}
files = {"image": open("foto_usuario.jpg", "rb")}
data = {"user_id": 25}

response = requests.post(url, headers=headers, files=files, data=data)
print(response.json())
```

### Caso 2: Registrar visitante sin cuenta

```python
files = {"image": open("foto_visitante.jpg", "rb")}
data = {
    "full_name": "María López",
    "access_level": "visitor",
    "notes": "Visita semanal los martes",
    "expires_at": "2025-12-31"
}

response = requests.post(url, headers=headers, files=files, data=data)
print(response.json())
```

### Caso 3: Reconocer rostro desconocido

```python
url = "http://localhost:8000/api/v1/faces/recognize"
files = {"image": open("rostro_camara.jpg", "rb")}
data = {"threshold": 0.4, "top_n": 1}

response = requests.post(url, headers=headers, files=files, data=data)
result = response.json()

if result["match_found"]:
    print(f"Rostro identificado con {result['confidence']*100:.1f}% confianza")
    print(f"Tipo: {result['face']['type']}")
else:
    print("Rostro desconocido")
```

---

## Consideraciones Técnicas

### Performance

- El endpoint de reconocimiento puede ser lento con muchos rostros (O(n))
- **Optimizaciones futuras**:
  - Usar índices de vectores (FAISS, Annoy)
  - Cachear embeddings en Redis
  - Implementar búsqueda aproximada (ANN)

### Seguridad

- **Validación de imágenes**: Solo aceptar formatos de imagen válidos
- **Límite de tamaño**: Configurar max file size en FastAPI
- **Permisos**: Verificar rol del usuario si es necesario (ADMIN vs USER)

### Transacciones

- Usar transacciones DB para operaciones que modifican múltiples tablas
- Ejemplo: `link_user` debe eliminar metadata y actualizar face atómicamente

### Manejo de Errores

- **400**: Imagen inválida o sin rostro
- **403**: Sin permiso (cross-organization)
- **404**: Rostro no encontrado
- **409**: Rostro duplicado
- **500**: Error al procesar imagen con DeepFace

---

## Testing

### Test de creación de rostro

```bash
# Crear rostro de usuario
curl -X POST http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@test_face.jpg" \
  -F "user_id=1"

# Crear rostro sin usuario
curl -X POST http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@test_face.jpg" \
  -F "full_name=Test User" \
  -F "access_level=visitor"
```

### Test de reconocimiento

```bash
# Reconocer rostro
curl -X POST http://localhost:8000/api/v1/faces/recognize \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@test_face.jpg" \
  -F "threshold=0.4"
```

---

## Troubleshooting

### Error: "Cliente S3 no inicializado"

**Causa**: Variables de S3 no configuradas en `.env`

**Solución**:
```env
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
S3_BUCKET_NAME=your-bucket
```

### Error: "No se detectó ningún rostro"

**Causa**: Imagen no contiene rostro detectable o está mal enfocada

**Solución**:
- Usar imagen con rostro frontal claro
- Buena iluminación
- Resolución mínima 224x224

### Error: "Ya existe un rostro muy similar"

**Causa**: Detección de duplicado activada

**Solución**:
- Verificar rostros existentes con `GET /api/v1/faces`
- Si es legítimo, ajustar threshold de duplicados en `recognition_service.py`

---

## Próximas Mejoras

- [ ] Implementar búsqueda vectorial con FAISS
- [ ] Agregar soporte para múltiples rostros por usuario
- [ ] Sistema de auditoría de reconocimientos
- [ ] Dashboard de estadísticas de reconocimiento
- [ ] Export/Import de rostros
- [ ] Integración con cámaras en tiempo real

---

## Soporte

Para reportar issues o contribuir:
- GitHub: [URL del repositorio]
- Email: soporte@vigilancia-api.com

---

**Versión**: 1.0.0
**Fecha**: 2025-11-03
**Autor**: Claude Code Assistant
