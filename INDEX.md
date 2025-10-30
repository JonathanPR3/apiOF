# 📚 API de Vigilancia - MySQL Edition

## 🎯 Inicio Aquí

¡Bienvenido! Tu API ha sido completamente migrada de **DynamoDB + AWS Cognito** a **MySQL + JWT**.

---

## 📖 ¿Por Dónde Empezar?

### 🚀 Si Quieres Empezar Rápido
**Lee:** [QUICKSTART.md](QUICKSTART.md)
- Instrucciones paso a paso
- Con Docker o instalación local
- Listo en 5 minutos

### 📋 Si Quieres Ver un Resumen
**Lee:** [RESUMEN.md](RESUMEN.md)
- Resumen ejecutivo de todos los cambios
- Comparativas antes/después
- Lista completa de archivos
- Comandos útiles

### 📚 Si Quieres Documentación Completa
**Lee:** [README.md](README.md)
- Documentación detallada
- Instalación y configuración
- Guía de uso completa
- Troubleshooting

### 🔄 Si Vienes de la Versión Anterior
**Lee:** [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)
- Guía detallada de migración
- Cambios en código
- Script de migración de datos
- Checklist completo

---

## 📦 Archivos en Este Paquete

### 🐍 Código Python
- `main.py` - Aplicación FastAPI principal
- `database.py` - Modelos SQLAlchemy y configuración
- `models.py` - Modelos Pydantic para validación
- `services.py` - Lógica de negocio
- `endpoints.py` - Endpoints HTTP
- `auth_service.py` - Autenticación JWT y bcrypt
- `auth_middleware.py` - Middleware de autenticación
- `utils.py` - Scripts de utilidades

### 🐳 Docker
- `docker-compose.yml` - Orquestación de servicios
- `Dockerfile` - Imagen Docker de la API
- `.dockerignore` - Archivos a ignorar
- `init.sql` - Script de inicialización MySQL

### ⚙️ Configuración
- `requirements.txt` - Dependencias Python
- `.env.example` - Plantilla variables de entorno

### 📖 Documentación
- `INDEX.md` - Este archivo (punto de entrada)
- `README.md` - Documentación completa
- `QUICKSTART.md` - Inicio rápido
- `RESUMEN.md` - Resumen ejecutivo
- `MIGRATION_GUIDE.md` - Guía de migración

### 🧪 Testing
- `test_api.py` - Suite de pruebas automatizadas

---

## ⚡ Inicio Ultra Rápido

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales MySQL

# 3. Crear base de datos e inicializar tablas
mysql -u root -p < init.sql

# 4. Ejecutar la aplicación
python main.py
# O con uvicorn: uvicorn main:app --reload

# 5. Setup datos demo (opcional)
python utils.py setup

# 6. Verificar
curl http://localhost:8000/health

# 7. Login con usuario demo
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@demo.com","password":"admin123456"}'
```

---

## 🔑 Credenciales Demo

Si usas Docker o ejecutas `init.sql`, tendrás:

**Usuario Administrador**
- Email: `admin@demo.com`
- Password: `admin123456`

**Base de Datos MySQL**
- Host: `localhost`
- Puerto: `3306`
- Usuario: `vigilancia_user`
- Password: `vigilancia_pass`
- Database: `vigilancia_db`

---

## 🌐 URLs Importantes

Una vez ejecutando:

- **API**: http://localhost:8000
- **Documentación Swagger**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health
- **Adminer (MySQL UI)**: http://localhost:8080

---

## 🎓 Flujo de Trabajo Típico

### 1. Registrar un Usuario
```bash
POST /auth/register
{
  "email": "usuario@ejemplo.com",
  "password": "password123",
  "name": "Juan",
  "organization_id": 1
}
```

### 2. Hacer Login
```bash
POST /auth/login
{
  "email": "usuario@ejemplo.com",
  "password": "password123"
}
# Guarda el access_token de la respuesta
```

### 3. Usar Endpoints Protegidos
```bash
GET /auth/me
Authorization: Bearer <tu-access-token>
```

### 4. Explorar Más
- Ve a http://localhost:8000/docs
- Prueba todos los endpoints interactivamente

---

## 🧪 Ejecutar Tests

```bash
# Asegúrate de que la API esté corriendo
python main.py

# En otra terminal, ejecuta los tests
python test_api.py
```

---

## 📊 Principales Cambios

| Aspecto | Antes | Ahora |
|---------|-------|-------|
| **Base de Datos** | DynamoDB | MySQL |
| **Autenticación** | AWS Cognito | JWT Custom |
| **Contraseñas** | Cognito | bcrypt |
| **ORM** | boto3 | SQLAlchemy |
| **IDs** | UUID strings | BIGINT |

---

## 🆘 ¿Problemas?

### La API no inicia
1. Verifica que MySQL esté corriendo
2. Revisa las credenciales en `.env`
3. Ejecuta `init.sql` para crear tablas

### Error "Token inválido"
- Los tokens expiran en 60 minutos
- Haz login nuevamente

### Puerto 8000 en uso
- Cambia el puerto en `docker-compose.yml` o
- Ejecuta: `uvicorn main:app --port 8001`

### Más ayuda
- Consulta [README.md](README.md)
- Revisa [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)
- Lee el troubleshooting en [RESUMEN.md](RESUMEN.md)

---

## 🎯 Próximos Pasos Sugeridos

1. ✅ **Probar la API** - Usa QUICKSTART.md
2. 📖 **Leer documentación** - README.md
3. 🔐 **Configurar producción** - Cambiar JWT_SECRET_KEY
4. 🧪 **Ejecutar tests** - test_api.py
5. 🚀 **Deploy** - Seguir guía en README.md

---

## 📚 Estructura de Documentación

```
📄 INDEX.md (estás aquí)
   ├── 🚀 QUICKSTART.md ────► Inicio rápido
   ├── 📋 RESUMEN.md ────────► Resumen ejecutivo
   ├── 📖 README.md ─────────► Documentación completa
   └── 🔄 MIGRATION_GUIDE.md ► Guía de migración
```

---

## 💡 Tips Rápidos

### Ver Logs con Docker
```bash
docker-compose logs -f api
```

### Crear Usuario Admin
```bash
python utils.py create-admin \
  admin@tuempresa.com \
  tupassword \
  "Admin" \
  1
```

### Resetear Contraseña
```bash
python utils.py reset-password \
  usuario@ejemplo.com \
  nuevapassword
```

### Listar Usuarios
```bash
python utils.py list-users
```

---

## 🌟 Características Principales

✅ **Autenticación JWT** - Tokens seguros y stateless
✅ **Contraseñas Cifradas** - bcrypt con factor 12
✅ **Base de Datos Relacional** - MySQL con foreign keys
✅ **Roles y Permisos** - Admin y User roles
✅ **Multi-Organización** - Soporte para múltiples organizaciones
✅ **API RESTful** - Endpoints bien estructurados
✅ **Documentación Auto** - Swagger UI incluida
✅ **Docker Ready** - docker-compose.yml incluido
✅ **Testing Suite** - Tests automatizados
✅ **Utilities** - Scripts de ayuda incluidos

---

## 📞 Información Adicional

- **Versión**: 2.0.0
- **Framework**: FastAPI
- **Base de Datos**: MySQL 8.0+
- **Python**: 3.8+
- **Autenticación**: JWT (python-jose)
- **Hash**: bcrypt

---

## 🎉 ¡Listo para Empezar!

Elige tu camino:

1. **Quiero empezar YA** → [QUICKSTART.md](QUICKSTART.md)
2. **Quiero entender todo** → [README.md](README.md)
3. **Vengo de la v1.0** → [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)
4. **Quiero un resumen** → [RESUMEN.md](RESUMEN.md)

---

**¿Dudas?** Todos los detalles están en la documentación. ¡Éxito! 🚀
