# Sistema de Verificación de Email

## Descripción

Este sistema permite verificar la cuenta de los usuarios mediante un código de 6 dígitos enviado por correo electrónico al momento del registro.

## Características Implementadas

- ✅ Generación automática de código de 6 dígitos al registrarse
- ✅ Envío de código por correo electrónico con diseño profesional
- ✅ Verificación de código con validación de expiración (10 minutos)
- ✅ Reenvío de código si el usuario lo necesita
- ✅ Campo `is_verified` en el modelo de usuario
- ✅ Modo desarrollo que imprime el código en consola sin necesidad de configurar email

## Configuración

### 1. Ejecutar la migración de base de datos

Ejecuta el siguiente archivo SQL en tu base de datos MySQL:

```bash
mysql -u root -p vigilancia_db < migrations/add_email_verification_fields.sql
```

O ejecuta manualmente:

```sql
ALTER TABLE users
ADD COLUMN is_verified INT NOT NULL DEFAULT 0 COMMENT '0 = no verificado, 1 = verificado',
ADD COLUMN verification_code VARCHAR(10) NULL COMMENT 'Código de verificación de 6 dígitos',
ADD COLUMN verification_code_expires_at TIMESTAMP NULL COMMENT 'Fecha de expiración del código';

CREATE INDEX idx_verification_code ON users(verification_code);

UPDATE users SET is_verified = 1 WHERE is_verified = 0;
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

Esto instalará `yagmail==0.15.293` para el envío de correos.

### 3. Configurar variables de entorno

Agrega las siguientes variables a tu archivo `.env`:

```env
# Email Configuration
EMAIL_ENABLED=true
EMAIL_USER=tu_email@gmail.com
EMAIL_PASSWORD=tu_app_password_aqui
```

#### Para Gmail:

1. Ve a tu cuenta de Google: https://myaccount.google.com/
2. En "Seguridad", activa la "Verificación en dos pasos"
3. Luego ve a "Contraseñas de aplicaciones": https://myaccount.google.com/apppasswords
4. Genera una contraseña de aplicación para "Correo"
5. Usa esa contraseña de 16 caracteres en `EMAIL_PASSWORD`

#### Modo Desarrollo (sin configurar email):

Si no configuras las credenciales de email o estableces `EMAIL_ENABLED=false`, el sistema funcionará en **modo desarrollo** e imprimirá el código de verificación en la consola:

```
[MODO DESARROLLO] Código de verificación para usuario@example.com: 123456
```

## Endpoints

### 1. Registro de Usuario (modificado)

**POST** `/auth/register`

Al registrarse, el usuario recibirá un correo con un código de verificación de 6 dígitos.

**Request:**
```json
{
  "email": "usuario@example.com",
  "password": "password123",
  "name": "Juan",
  "last_name": "Pérez",
  "mother_last_name": "González"
}
```

**Response:**
```json
{
  "id": 1,
  "email": "usuario@example.com",
  "name": "Juan",
  "last_name": "Pérez",
  "mother_last_name": "González",
  "role": "ADMIN",
  "organization_id": 1,
  "is_verified": false,
  "created_at": null
}
```

### 2. Verificar Código de Email

**POST** `/auth/verify-email`

Verifica el código de 6 dígitos enviado por correo.

**Request:**
```json
{
  "email": "usuario@example.com",
  "verification_code": "123456"
}
```

**Response (200 OK):**
```json
{
  "message": "Email verificado exitosamente",
  "verified": true
}
```

**Errores posibles:**
- `400`: Código inválido, expirado o email ya verificado
- `404`: Usuario no encontrado

### 3. Reenviar Código de Verificación

**POST** `/auth/resend-verification`

Reenvía un nuevo código de verificación si el anterior expiró.

**Request:**
```json
{
  "email": "usuario@example.com"
}
```

**Response (200 OK):**
```json
{
  "message": "Código de verificación enviado exitosamente",
  "sent": true
}
```

**Errores posibles:**
- `400`: Email ya verificado
- `404`: Usuario no encontrado

## Flujo de Uso

### Flujo Completo

```mermaid
sequenceDiagram
    participant U as Usuario
    participant A as API
    participant DB as Base de Datos
    participant E as Servicio Email

    U->>A: POST /auth/register
    A->>DB: Crear usuario (is_verified=0)
    A->>DB: Generar código (expira en 10 min)
    A->>E: Enviar correo con código
    E->>U: Correo con código 123456
    A->>U: Usuario creado (is_verified=false)

    U->>A: POST /auth/verify-email {code: "123456"}
    A->>DB: Validar código y expiración
    DB->>A: Código válido
    A->>DB: Actualizar is_verified=1
    A->>U: Email verificado exitosamente

    alt Código expiró
        U->>A: POST /auth/resend-verification
        A->>DB: Generar nuevo código
        A->>E: Enviar nuevo correo
        E->>U: Nuevo código 654321
    end
```

### Ejemplo en JavaScript (Frontend)

```javascript
// 1. Registro
const register = async () => {
  const response = await fetch('http://localhost:8000/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      email: 'usuario@example.com',
      password: 'password123',
      name: 'Juan'
    })
  });

  const data = await response.json();
  console.log('Usuario creado, verificado:', data.is_verified); // false

  // Mostrar formulario para ingresar código
};

// 2. Verificar código
const verifyEmail = async (code) => {
  const response = await fetch('http://localhost:8000/auth/verify-email', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      email: 'usuario@example.com',
      verification_code: code
    })
  });

  if (response.ok) {
    console.log('Email verificado!');
    // Redirigir al login o dashboard
  } else {
    const error = await response.json();
    console.error('Error:', error.detail);
  }
};

// 3. Reenviar código
const resendCode = async () => {
  const response = await fetch('http://localhost:8000/auth/resend-verification', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      email: 'usuario@example.com'
    })
  });

  if (response.ok) {
    console.log('Código reenviado!');
  }
};
```

## Diseño del Correo

El correo enviado tiene un diseño profesional con:
- Header con título "Bienvenido al Sistema de Vigilancia"
- Saludo personalizado con el nombre del usuario
- Código destacado en grande y con espaciado entre letras
- Recordatorio de expiración en 10 minutos
- Footer con disclaimer de correo automático

## Notas de Seguridad

1. **Los códigos expiran en 10 minutos** para mayor seguridad
2. **Los usuarios existentes se marcan como verificados** al ejecutar la migración
3. **El código se elimina** después de una verificación exitosa
4. **No se permite verificar un email ya verificado**
5. **Los códigos son de 6 dígitos numéricos** fáciles de recordar

## Modificaciones Futuras Sugeridas

1. **Bloquear login si no está verificado:**
   - Modificar `UserService.authenticate_user()` para verificar `is_verified`

2. **Agregar límite de intentos:**
   - Contador de intentos fallidos
   - Bloqueo temporal después de N intentos

3. **Agregar límite de reenvíos:**
   - Máximo 3 reenvíos por hora
   - Rate limiting

4. **Enviar email de bienvenida** después de verificar

## Troubleshooting

### El correo no se envía

1. Verifica que `EMAIL_ENABLED=true` en `.env`
2. Verifica que `EMAIL_USER` y `EMAIL_PASSWORD` estén correctos
3. Para Gmail, asegúrate de usar una **contraseña de aplicación**, no tu contraseña normal
4. Revisa la consola para ver mensajes de error

### El código siempre dice "expirado"

- Verifica que la zona horaria del servidor coincida con la de la base de datos
- Los códigos expiran en 10 minutos exactos desde su generación

### Error al ejecutar migración

- Asegúrate de que la base de datos esté corriendo
- Verifica que tengas permisos de ALTER TABLE
- Si la columna ya existe, comenta las líneas de ALTER TABLE

## Soporte

Para más información o reportar problemas, consulta la documentación principal del proyecto.
