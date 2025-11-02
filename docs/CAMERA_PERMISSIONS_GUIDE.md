# Guía de Sistema de Permisos de Cámaras

## Descripción General

El sistema de permisos de cámaras permite a los **ADMIN** controlar qué cámaras pueden ver los usuarios **USER**. Por defecto:

- **ADMIN**: Tiene acceso a TODAS las cámaras de su organización (automático, sin permisos explícitos)
- **USER**: Solo puede ver las cámaras que un ADMIN le haya asignado explícitamente

## Arquitectura

### Base de Datos

Nueva tabla `user_camera_permissions`:
```sql
CREATE TABLE user_camera_permissions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT NOT NULL,           -- Usuario con el permiso
    camera_id BIGINT NOT NULL,         -- Cámara permitida
    granted_by BIGINT NOT NULL,        -- Admin que otorgó el permiso
    granted_at TIMESTAMP,              -- Fecha de asignación
    UNIQUE KEY (user_id, camera_id)
);
```

### Migración

Para aplicar la migración:
```bash
mysql -u root -p vigilancia < migrations/add_user_camera_permissions.sql
```

## Endpoints Disponibles

Todos los endpoints de permisos están bajo el prefijo `/permissions`.

### 1. Otorgar Permiso Individual

**POST /permissions/grant**

Otorga permiso a un usuario para ver una cámara específica.

**Permisos requeridos:** ADMIN

**Request:**
```json
{
  "user_id": 5,
  "camera_id": 10
}
```

**Response 201:**
```json
{
  "message": "Permiso otorgado exitosamente",
  "user_id": 5,
  "camera_id": 10,
  "granted_by": 1,
  "granted_at": "2025-11-02T10:00:00"
}
```

**Errores posibles:**
- `400`: Usuario objetivo es ADMIN (ya tienen acceso completo)
- `403`: Usuario autenticado no es ADMIN
- `404`: Usuario o cámara no encontrados
- `409`: El permiso ya existe
- `500`: Error al crear el permiso

---

### 2. Otorgar Múltiples Permisos

**POST /permissions/grant-batch**

Otorga acceso a múltiples cámaras a un usuario en una sola operación.

**Permisos requeridos:** ADMIN

**Request:**
```json
{
  "user_id": 5,
  "camera_ids": [1, 2, 3, 10]
}
```

**Response 200:**
```json
{
  "message": "Operación completada. 3 permisos otorgados.",
  "granted": [1, 2, 3],
  "already_exists": [10],
  "errors": [],
  "total_processed": 4,
  "total_granted": 3
}
```

---

### 3. Revocar Permiso Individual

**DELETE /permissions/revoke?user_id=5&camera_id=10**

Revoca el permiso de un usuario para una cámara.

**Permisos requeridos:** ADMIN

**Response 200:**
```json
{
  "message": "Permiso revocado exitosamente",
  "user_id": 5,
  "user_name": "Juan Pérez",
  "camera_id": 10,
  "camera_alias": "Cámara Entrada"
}
```

**Errores posibles:**
- `403`: Solo ADMIN puede revocar
- `404`: Usuario, cámara o permiso no encontrados
- `500`: Error al revocar

---

### 4. Revocar Todos los Permisos de un Usuario

**DELETE /permissions/revoke-all/{user_id}**

Elimina todos los permisos de cámaras de un usuario.

**Permisos requeridos:** ADMIN

**Response 200:**
```json
{
  "message": "Todos los permisos del usuario 'Juan' han sido revocados",
  "user_id": 5,
  "user_name": "Juan Pérez",
  "revoked_count": 8
}
```

---

### 5. Listar Cámaras de un Usuario

**GET /permissions/user/{user_id}/cameras**

Obtiene todas las cámaras a las que un usuario tiene acceso.

**Permisos requeridos:** ADMIN o el propio USER

**Response 200:**
```json
{
  "user_id": 5,
  "user_name": "Juan Pérez",
  "user_email": "juan@example.com",
  "role": "USER",
  "cameras": [
    {
      "camera_id": 1,
      "alias": "Cámara Entrada",
      "location": "Entrada principal",
      "ip_address": "192.168.1.100",
      "port": 554
    }
  ],
  "total_cameras": 1
}
```

**Nota:** Si el usuario es ADMIN, devuelve TODAS las cámaras de la organización.

---

### 6. Listar Usuarios con Acceso a una Cámara

**GET /permissions/camera/{camera_id}/users**

Obtiene todos los usuarios que tienen acceso a una cámara.

**Permisos requeridos:** ADMIN

**Response 200:**
```json
{
  "camera_id": 1,
  "camera_alias": "Cámara Entrada",
  "camera_location": "Entrada principal",
  "users": [
    {
      "user_id": 5,
      "name": "Juan Pérez",
      "email": "juan@example.com",
      "granted_at": "2025-11-02T10:00:00",
      "granted_by_name": "Admin Demo"
    }
  ],
  "total_users": 1
}
```

---

### 7. Verificar Acceso a Cámara

**GET /permissions/check-access?user_id=5&camera_id=10**

Verifica si un usuario tiene acceso a una cámara específica.

**Permisos requeridos:** ADMIN o el propio USER

**Response 200:**
```json
{
  "user_id": 5,
  "camera_id": 10,
  "has_access": true,
  "reason": "Permiso explícito otorgado"
}
```

**Posibles razones:**
- `"Usuario es ADMIN (acceso completo)"`
- `"Permiso explícito otorgado"`
- `"No tiene permiso para esta cámara"`
- `"Usuario no encontrado"`

---

### 8. Estadísticas de Permisos

**GET /permissions/stats**

Obtiene estadísticas generales de permisos de la organización.

**Permisos requeridos:** ADMIN

**Response 200:**
```json
{
  "organization_id": 1,
  "total_cameras": 10,
  "total_users": 15,
  "total_permissions": 45,
  "cameras_with_restrictions": 8,
  "users_with_access": 12
}
```

---

## Endpoints de Cámaras Modificados

### GET /cameras

**Comportamiento actualizado:**
- **ADMIN**: Devuelve TODAS las cámaras de la organización
- **USER**: Devuelve solo las cámaras con permiso explícito

**Ejemplo como USER:**
```bash
# Si no tienes permisos asignados
GET /cameras
# Response: {"cameras": [], "total": 0, "organization_id": 1}

# Después de que el admin te asigne permisos
GET /cameras
# Response: {"cameras": [...], "total": 3, "organization_id": 1}
```

### GET /cameras/{camera_id}

**Comportamiento actualizado:**
- **ADMIN**: Puede acceder a cualquier cámara de su organización
- **USER**: Solo si tiene permiso explícito para esa cámara

**Error 403 si USER sin permiso:**
```json
{
  "detail": "No tienes permiso para acceder a la cámara 'Entrada Principal'"
}
```

---

## Flujo de Trabajo Típico

### Escenario: Admin asigna cámaras a un nuevo empleado

1. **Admin crea cámaras** (si no existen):
```bash
POST /cameras
{
  "alias": "Cámara Entrada",
  "ip_address": "192.168.1.100",
  "port": 554
}
```

2. **Admin otorga permisos al usuario**:
```bash
POST /permissions/grant-batch
{
  "user_id": 5,
  "camera_ids": [1, 2, 3]
}
```

3. **Usuario consulta sus cámaras**:
```bash
GET /cameras
# Ve solo las cámaras 1, 2, 3
```

4. **Usuario intenta ver transmisión**:
```bash
GET /cameras/1
# ✅ OK - Tiene permiso

GET /cameras/10
# ❌ 403 - No tiene permiso
```

5. **Admin revisa quién tiene acceso a cámara crítica**:
```bash
GET /permissions/camera/1/users
# Ve lista de todos los usuarios con acceso
```

6. **Admin revoca acceso cuando empleado cambia de área**:
```bash
DELETE /permissions/revoke-all/5
# Todos los permisos del usuario 5 son revocados
```

---

## Casos de Uso Avanzados

### 1. Dar acceso temporal

```python
# Otorgar permisos
POST /permissions/grant {"user_id": 5, "camera_id": 1}

# Después del periodo
DELETE /permissions/revoke?user_id=5&camera_id=1
```

### 2. Auditar accesos a cámara sensible

```bash
# Ver quién tiene acceso
GET /permissions/camera/1/users

# Resultado incluye quién otorgó el permiso y cuándo
```

### 3. Usuario consulta sus propios permisos

```bash
# Como USER (user_id=5)
GET /permissions/user/5/cameras

# Solo puedes consultar tus propios permisos
# Intentar GET /permissions/user/6/cameras → 403
```

---

## Errores Comunes

### 1. Intentar dar permisos a un ADMIN
```
POST /permissions/grant {"user_id": 1, "camera_id": 1}
→ 400: Los administradores ya tienen acceso a todas las cámaras
```

**Solución:** Los ADMIN no necesitan permisos explícitos.

### 2. Usuario no ve ninguna cámara
```
GET /cameras
→ {"cameras": [], "total": 0}
```

**Solución:** El ADMIN debe asignar permisos con `POST /permissions/grant`.

### 3. Permiso duplicado
```
POST /permissions/grant {"user_id": 5, "camera_id": 1}
→ 409: El usuario ya tiene permiso para esta cámara
```

**Solución:** El permiso ya existe, no es necesario crearlo de nuevo.

---

## Seguridad

### Validaciones implementadas

1. **Solo ADMIN puede otorgar/revocar permisos**
2. **No se pueden crear permisos duplicados** (constraint único en BD)
3. **Los permisos se eliminan en cascada** cuando se borra un usuario o cámara
4. **USER solo puede consultar sus propios permisos**
5. **Todas las operaciones validan que el recurso pertenezca a la organización**

### Buenas prácticas

- ✅ **Principio de mínimo privilegio**: Solo dar acceso a las cámaras necesarias
- ✅ **Auditoría**: Revisar regularmente `GET /permissions/stats` y `/camera/{id}/users`
- ✅ **Revocación**: Revocar permisos cuando un usuario ya no los necesita
- ✅ **Roles**: Usar ADMIN solo para usuarios de confianza

---

## Ejemplos con cURL

### Otorgar permiso
```bash
curl -X POST http://localhost:8000/permissions/grant \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 5, "camera_id": 1}'
```

### Listar cámaras como USER
```bash
curl -X GET http://localhost:8000/cameras \
  -H "Authorization: Bearer <user-token>"
```

### Verificar acceso
```bash
curl -X GET "http://localhost:8000/permissions/check-access?user_id=5&camera_id=1" \
  -H "Authorization: Bearer <token>"
```

---

## Swagger UI

Toda la documentación está disponible en:
```
http://localhost:8000/docs
```

Busca la sección **"Camera Permissions"** para probar los endpoints interactivamente.

---

## Soporte

Si encuentras problemas:
1. Verifica que la migración SQL se haya ejecutado correctamente
2. Confirma que el usuario sea ADMIN para operaciones de gestión
3. Revisa los logs del servidor para mensajes de error detallados
4. Consulta las estadísticas con `/permissions/stats`

---

## Próximas Mejoras (Roadmap)

- [ ] Permisos con fecha de expiración automática
- [ ] Permisos por grupos de usuarios
- [ ] Historial de cambios de permisos (audit log)
- [ ] Notificaciones cuando se otorgan/revocan permisos
- [ ] API para duplicar permisos de un usuario a otro
