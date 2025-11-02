# Módulo de Gestión de Cámaras RTSP

Documentación completa del módulo de gestión de cámaras del sistema de vigilancia.

---

## Descripción General

El módulo de cámaras permite gestionar cámaras RTSP (Real Time Streaming Protocol) asociadas a organizaciones. Cada cámara tiene un alias único dentro de su organización, dirección IP, puerto y credenciales opcionales.

---

## Estructura de Archivos

```
app/
├── models/
│   └── camera_models.py          # DTOs (CameraCreate, CameraUpdate, CameraResponse)
├── services/
│   └── camera_service.py         # Lógica de negocio
└── endpoints/
    └── camera_endpoints.py       # Endpoints REST
```

---

## Modelos de Datos (DTOs)

### CameraCreate
Usado para crear una nueva cámara.

**Campos obligatorios:**
- `alias` (string): Nombre único de la cámara dentro de la organización
- `ip_address` (string): Dirección IP válida (IPv4 o IPv6)
- `port` (integer): Puerto RTSP (1-65535)

**Campos opcionales:**
- `rtsp_url` (string): URL RTSP completa
- `username` (string): Usuario para autenticación RTSP
- `password` (string): Contraseña para autenticación RTSP
- `location` (string): Ubicación física de la cámara
- `description` (string): Descripción adicional

**Ejemplo:**
```json
{
  "alias": "Cámara Entrada Principal",
  "ip_address": "192.168.1.100",
  "port": 554,
  "rtsp_url": "rtsp://192.168.1.100:554/stream1",
  "username": "admin",
  "password": "password123",
  "location": "Entrada principal del edificio",
  "description": "Cámara HD con visión nocturna"
}
```

### CameraUpdate
Usado para actualizar una cámara existente. Todos los campos son opcionales.

**Ejemplo:**
```json
{
  "alias": "Cámara Entrada Actualizada",
  "location": "Nueva ubicación"
}
```

### CameraResponse
Respuesta del servidor al consultar cámaras.

**Campos:**
- Todos los campos de creación
- `id` (integer): ID único de la cámara
- `organization_id` (integer): ID de la organización
- `created_at` (datetime): Fecha de creación

---

## Endpoints REST

### Base URL: `/cameras`

### 1. Crear Cámara
**POST** `/cameras`

**Permisos:** Solo ADMIN

**Request Body:**
```json
{
  "alias": "Cámara 1",
  "ip_address": "192.168.1.100",
  "port": 554
}
```

**Response:** `201 Created`
```json
{
  "id": 1,
  "alias": "Cámara 1",
  "ip_address": "192.168.1.100",
  "port": 554,
  "organization_id": 1,
  "created_at": "2025-11-02T10:00:00"
}
```

**Errores:**
- `400` - IP inválida o puerto fuera de rango
- `403` - Usuario no es ADMIN
- `409` - Alias ya existe en la organización
- `500` - Error interno

---

### 2. Listar Cámaras
**GET** `/cameras`

**Permisos:** ADMIN y USER

**Response:** `200 OK`
```json
{
  "cameras": [
    {
      "id": 1,
      "alias": "Cámara 1",
      "ip_address": "192.168.1.100",
      "port": 554,
      "organization_id": 1,
      "created_at": "2025-11-02T10:00:00"
    }
  ],
  "total": 1,
  "organization_id": 1
}
```

---

### 3. Obtener Cámara por ID
**GET** `/cameras/{camera_id}`

**Permisos:** ADMIN y USER

**Response:** `200 OK`
```json
{
  "id": 1,
  "alias": "Cámara 1",
  "ip_address": "192.168.1.100",
  "port": 554,
  "organization_id": 1,
  "created_at": "2025-11-02T10:00:00"
}
```

**Errores:**
- `404` - Cámara no encontrada o no pertenece a la organización

---

### 4. Actualizar Cámara
**PUT** `/cameras/{camera_id}`

**Permisos:** Solo ADMIN

**Request Body:**
```json
{
  "alias": "Cámara Principal Actualizada",
  "location": "Nueva ubicación"
}
```

**Response:** `200 OK`
```json
{
  "id": 1,
  "alias": "Cámara Principal Actualizada",
  "ip_address": "192.168.1.100",
  "port": 554,
  "location": "Nueva ubicación",
  "organization_id": 1,
  "created_at": "2025-11-02T10:00:00"
}
```

**Errores:**
- `400` - Datos inválidos
- `403` - Usuario no es ADMIN
- `404` - Cámara no encontrada
- `409` - Nuevo alias ya existe
- `500` - Error interno

---

### 5. Eliminar Cámara
**DELETE** `/cameras/{camera_id}`

**Permisos:** Solo ADMIN

**Response:** `200 OK`
```json
{
  "message": "Cámara eliminada exitosamente",
  "camera_id": 1,
  "alias": "Cámara 1"
}
```

**Errores:**
- `403` - Usuario no es ADMIN
- `404` - Cámara no encontrada
- `500` - Error interno

---

### 6. Probar Conexión
**GET** `/cameras/{camera_id}/test-connection`

**Permisos:** Solo ADMIN

**Response:** `200 OK`
```json
{
  "camera_id": 1,
  "alias": "Cámara 1",
  "rtsp_url": "rtsp://admin:password@192.168.1.100:554/stream",
  "status": "pending",
  "message": "URL RTSP construida. Implementa test de conexión real."
}
```

**Nota:** Este endpoint requiere implementación adicional con OpenCV o ffmpeg para probar la conexión real.

---

### 7. Estadísticas de Cámaras
**GET** `/cameras/stats/summary`

**Permisos:** ADMIN y USER

**Response:** `200 OK`
```json
{
  "organization_id": 1,
  "total_cameras": 5,
  "cameras_by_location": {
    "Entrada Principal": 2,
    "Patio Trasero": 2,
    "Sin ubicación": 1
  }
}
```

---

## Validaciones

### 1. Validación de IP
- **IPv4:** Formato `192.168.1.100`
- **IPv6:** Formato `2001:0db8:85a3:0000:0000:8a2e:0370:7334`
- Se valida usando la librería `ipaddress` de Python

**Ejemplos válidos:**
```
192.168.1.100
10.0.0.1
2001:0db8::1
```

**Ejemplos inválidos:**
```
999.999.999.999
192.168.1
localhost
camara-1
```

---

### 2. Validación de Puerto
- **Rango:** 1 - 65535
- **Tipo:** Número entero

**Puertos comunes RTSP:**
- `554` - Puerto estándar RTSP
- `8554` - Puerto alternativo común
- `88` - Algunas cámaras Hikvision

---

### 3. Validación de Alias
- **Requerido:** Sí
- **Único:** Dentro de la organización
- **Longitud:** 1-100 caracteres
- **Espacios:** Se eliminan al inicio y final

**Ejemplos válidos:**
```
"Cámara Entrada Principal"
"CAM-001"
"Patio Trasero"
```

**Ejemplos inválidos:**
```
""  (vacío)
"   "  (solo espacios)
```

---

## Permisos y Seguridad

### Matriz de Permisos

| Operación | ADMIN | USER |
|-----------|-------|------|
| Crear cámara | ✅ | ❌ |
| Listar cámaras | ✅ | ✅ |
| Ver cámara por ID | ✅ | ✅ |
| Actualizar cámara | ✅ | ❌ |
| Eliminar cámara | ✅ | ❌ |
| Probar conexión | ✅ | ❌ |
| Ver estadísticas | ✅ | ✅ |

### Restricciones por Organización

- **Aislamiento:** Los usuarios solo ven cámaras de su organización
- **Automático:** El `organization_id` se asigna automáticamente del usuario autenticado
- **No modificable:** No se puede cambiar la organización de una cámara

---

## Manejo de Errores

### Códigos HTTP

| Código | Significado | Cuándo ocurre |
|--------|-------------|---------------|
| `200` | OK | Operación exitosa |
| `201` | Created | Cámara creada |
| `400` | Bad Request | Datos inválidos (IP, puerto) |
| `403` | Forbidden | Sin permisos (no ADMIN) |
| `404` | Not Found | Cámara no existe o no pertenece a la org |
| `409` | Conflict | Alias duplicado |
| `500` | Server Error | Error interno |

### Ejemplos de Errores

**IP Inválida:**
```json
{
  "detail": "'999.999.999.999' no es una dirección IP válida (IPv4 o IPv6)"
}
```

**Puerto Inválido:**
```json
{
  "detail": "El puerto 99999 no es válido. Debe estar entre 1 y 65535"
}
```

**Alias Duplicado:**
```json
{
  "detail": "Ya existe una cámara con el alias 'Cámara 1' en esta organización"
}
```

**Sin Permisos:**
```json
{
  "detail": "Solo los administradores pueden crear cámaras"
}
```

**No Encontrada:**
```json
{
  "detail": "Cámara con ID 999 no encontrada o no pertenece a tu organización"
}
```

---

## Lógica de Negocio

### Flujo de Creación

1. **Autenticación:** Verificar que el usuario esté autenticado
2. **Autorización:** Verificar que el usuario sea ADMIN
3. **Validación de IP:** Verificar que la IP sea válida
4. **Validación de Puerto:** Verificar rango 1-65535
5. **Verificar Alias:** No debe existir en la organización
6. **Asignar Organización:** Automáticamente del usuario
7. **Guardar:** Insertar en base de datos
8. **Responder:** Devolver cámara creada

### Flujo de Actualización

1. **Autenticación y Autorización:** Usuario ADMIN
2. **Verificar Existencia:** Cámara debe existir en la organización
3. **Validar Cambios:** Si se cambia IP o puerto, revalidar
4. **Verificar Alias:** Si cambia, no debe existir otro con ese nombre
5. **Actualizar:** Aplicar cambios
6. **Responder:** Devolver cámara actualizada

### Flujo de Consulta

1. **Autenticación:** Usuario autenticado (ADMIN o USER)
2. **Filtrar por Organización:** Solo cámaras de su org
3. **Responder:** Lista de cámaras

---

## Ejemplos de Uso con cURL

### Crear Cámara
```bash
curl -X POST http://localhost:8000/cameras \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "alias": "Cámara Entrada",
    "ip_address": "192.168.1.100",
    "port": 554,
    "username": "admin",
    "password": "pass123"
  }'
```

### Listar Cámaras
```bash
curl -X GET http://localhost:8000/cameras \
  -H "Authorization: Bearer TU_TOKEN"
```

### Obtener por ID
```bash
curl -X GET http://localhost:8000/cameras/1 \
  -H "Authorization: Bearer TU_TOKEN"
```

### Actualizar
```bash
curl -X PUT http://localhost:8000/cameras/1 \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "location": "Nueva ubicación"
  }'
```

### Eliminar
```bash
curl -X DELETE http://localhost:8000/cameras/1 \
  -H "Authorization: Bearer TU_TOKEN"
```

---

## Integración con Detección

Las cámaras creadas aquí son las que se usan en el módulo de detección:

```python
# Iniciar simulación para una cámara específica
POST /api/detection/simulation/start
{
  "camera_id": 1,
  "interval_seconds": 10
}
```

El sistema de detección lee automáticamente la configuración RTSP de la cámara para procesar el stream de video.

---

## Próximos Pasos

### Funcionalidades Pendientes

1. **Test de Conexión Real:**
   - Implementar test RTSP con OpenCV o ffmpeg
   - Verificar credenciales
   - Validar stream activo

2. **Gestión de Estado:**
   - Estado online/offline
   - Última conexión exitosa
   - Health check automático

3. **Configuración Avanzada:**
   - Resolución de video
   - FPS (frames por segundo)
   - Codec de video
   - Grabación continua

4. **Monitoreo:**
   - Bitrate del stream
   - Latencia
   - Frames perdidos
   - Alertas de desconexión

---

Fecha de creación: 2025-11-02
Sistema: vigilancia-api
Versión: 3.0.0
