# Módulo de Gestión de Rostros Faciales - Guía Rápida

## Descripción

Sistema de reconocimiento facial con DeepFace (Facenet512) para la API de Vigilancia. Permite registrar y reconocer rostros de usuarios y visitantes con arquitectura multi-tenant.

## Instalación Rápida

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

**Nota**: La primera ejecución descargará modelos de DeepFace (~100MB).

### 2. Ejecutar migración SQL

```bash
mysql -u root -p vigilancia_db < migrations/add_face_metadata_and_timestamps.sql
```

### 3. Iniciar servidor

```bash
uvicorn app.main:app --reload
```

### 4. Verificar instalación

```bash
curl http://localhost:8000/health
```

Deberías ver `"faces"` en el array de features.

---

## Endpoints Disponibles

### 1. POST `/api/v1/faces` - Registrar rostro

**Request (multipart/form-data):**
- `image`: File (requerido)
- `user_id`: int (opcional - si es usuario registrado)
- `full_name`: str (obligatorio si user_id es null)
- `expires_at`: date (opcional)

**Ejemplo con cURL:**
```bash
# Rostro de usuario registrado
curl -X POST http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@foto.jpg" \
  -F "user_id=25"

# Rostro de visitante
curl -X POST http://localhost:8000/api/v1/faces \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@foto.jpg" \
  -F "full_name=María López"
```

**Response 201:**
```json
{
  "id": 45,
  "organization_id": 5,
  "user_id": null,
  "type": "non_user",
  "created_at": "2025-11-03T10:30:00Z"
}
```

---

### 2. GET `/api/v1/faces` - Listar rostros

**Query params:**
- `type`: "all" | "users" | "non_users" (default: "all")
- `search`: string (búsqueda en nombres)
- `page`: int (default: 1)
- `limit`: int (default: 20)

**Ejemplo:**
```bash
curl http://localhost:8000/api/v1/faces?type=all&page=1&limit=20 \
  -H "Authorization: Bearer TOKEN"
```

---

### 3. GET `/api/v1/faces/{face_id}` - Detalle de rostro

```bash
curl http://localhost:8000/api/v1/faces/1 \
  -H "Authorization: Bearer TOKEN"
```

---

### 4. PUT `/api/v1/faces/{face_id}` - Actualizar rostro

```bash
curl -X PUT http://localhost:8000/api/v1/faces/2 \
  -H "Authorization: Bearer TOKEN" \
  -F "full_name=María López Actualizado"
```

---

### 5. DELETE `/api/v1/faces/{face_id}` - Eliminar rostro

```bash
curl -X DELETE http://localhost:8000/api/v1/faces/2 \
  -H "Authorization: Bearer TOKEN"
```

---

### 6. POST `/api/v1/faces/recognize` - Reconocimiento facial

**Request:**
- `image`: File
- `threshold`: float (0-1, default: 0.4)
- `top_n`: int (1-10, default: 1)

**Ejemplo:**
```bash
curl -X POST http://localhost:8000/api/v1/faces/recognize \
  -H "Authorization: Bearer TOKEN" \
  -F "image=@foto_desconocida.jpg" \
  -F "threshold=0.4"
```

**Response (match encontrado):**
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
      "email": "jonathan@example.com"
    }
  }
}
```

**Response (sin match):**
```json
{
  "match_found": false,
  "message": "No se encontró coincidencia"
}
```

---

### 7. POST `/api/v1/faces/{face_id}/link-user` - Vincular a usuario

```bash
curl -X POST http://localhost:8000/api/v1/faces/2/link-user \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 25}'
```

---

### 8. POST `/api/v1/faces/{face_id}/unlink-user` - Desvincular de usuario

```bash
curl -X POST http://localhost:8000/api/v1/faces/1/unlink-user \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"full_name": "María López"}'
```

---

### 9. GET `/api/v1/faces/users/{user_id}/face` - Rostro de usuario

```bash
curl http://localhost:8000/api/v1/faces/users/25/face \
  -H "Authorization: Bearer TOKEN"
```

---

## Estructura de Base de Datos

### Tabla `faces`
```sql
id                 BIGINT (PK)
organization_id    BIGINT (FK)
user_id            BIGINT (FK, nullable)
embedding          TEXT (JSON array de 512 floats)
created_at         TIMESTAMP
updated_at         TIMESTAMP
```

### Tabla `face_metadata`
```sql
id           BIGINT (PK)
face_id      BIGINT (FK, UNIQUE)
full_name    VARCHAR(200)
expires_at   DATETIME
created_at   TIMESTAMP
updated_at   TIMESTAMP
```

---

## Reglas de Negocio

1. **Dos tipos de rostros:**
   - `user_id NOT NULL` → Rostro de usuario registrado
   - `user_id IS NULL` → Rostro de visitante (requiere metadata)

2. **Multi-tenancy:**
   - Todas las operaciones filtran por `organization_id`
   - No se permite acceso cross-organization

3. **Embeddings:**
   - Modelo: Facenet512 (DeepFace)
   - Tamaño: 512 dimensiones
   - Almacenamiento: JSON string en columna TEXT

4. **Reconocimiento:**
   - Algoritmo: Distancia coseno
   - Threshold default: 0.4
   - Confidence = 1 - distance

5. **Detección de duplicados:**
   - Threshold: 0.15 (más estricto que reconocimiento)
   - Automático al crear/actualizar rostro

---

## Ejemplos de Uso con Python

### Registrar rostro de visitante

```python
import requests

url = "http://localhost:8000/api/v1/faces"
headers = {"Authorization": "Bearer YOUR_TOKEN"}
files = {"image": open("foto_visitante.jpg", "rb")}
data = {"full_name": "María López", "expires_at": "2025-12-31"}

response = requests.post(url, headers=headers, files=files, data=data)
print(response.json())
```

### Reconocer rostro

```python
url = "http://localhost:8000/api/v1/faces/recognize"
files = {"image": open("rostro_camara.jpg", "rb")}
data = {"threshold": 0.4}

response = requests.post(url, headers=headers, files=files, data=data)
result = response.json()

if result["match_found"]:
    print(f"Rostro identificado: {result['face']['metadata']['full_name']}")
    print(f"Confianza: {result['confidence']*100:.1f}%")
else:
    print("Rostro desconocido")
```

---

## Troubleshooting

### Error: "No se detectó ningún rostro"
- **Causa**: Imagen no contiene rostro detectable
- **Solución**: Usar imagen frontal clara, buena iluminación, mínimo 224x224px

### Error: "Ya existe un rostro muy similar"
- **Causa**: Detección de duplicado activada
- **Solución**: Verificar rostros existentes con GET /api/v1/faces

### Error: "No module named 'deepface'"
- **Solución**: `pip install deepface`

---

## Documentación Completa

Ver `INSTALLATION_FACES.md` para guía detallada de instalación.

---

**Versión**: 1.0.0 (Simplificada)  
**Última actualización**: 2025-11-03
