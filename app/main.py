"""
FastAPI - Aplicación Principal con MySQL
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from app.endpoints.auth_endpoints import auth_router, users_router
from app.endpoints.invitation_endpoints import invitation_router
from app.endpoints.join_request_endpoints import join_request_router
from app.endpoints.organization_endpoints import organization_router
from app.endpoints.detection_endpoints import detection_router, ws_router
from app.endpoints.camera_endpoints import camera_router
from app.endpoints.permission_endpoints import permission_router
from app.endpoints.face_endpoints import face_router
from app.database import create_tables


# Lifespan event handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crear tablas al iniciar la aplicación"""
    print("Iniciando aplicacion...")
    try:
        create_tables()
        print("Aplicacion lista")
    except Exception as e:
        print(f"Error al iniciar: {e}")
    yield
    # Cleanup (si fuera necesario)
    print("Cerrando aplicacion...")


# Crear aplicación FastAPI
app = FastAPI(
    title="API de Vigilancia",
    description="API para sistema de vigilancia con detección de comportamientos",
    version="3.0.0",
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Manejador de errores de validación
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=400,
        content={"error": "Datos inválidos"}
    )

# Incluir routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(invitation_router)
app.include_router(join_request_router)
app.include_router(organization_router)
app.include_router(camera_router)  # Gestión de cámaras RTSP
app.include_router(permission_router)  # Permisos de acceso a cámaras
app.include_router(face_router)  # Gestión de rostros faciales
app.include_router(detection_router)  # Endpoints de detección
app.include_router(ws_router)  # WebSocket para notificaciones

# Endpoint de salud
@app.get("/health")
async def health_check():
    """Verificar estado de la API"""
    from app.services.notification_service import get_connection_manager

    connection_manager = get_connection_manager()

    return {
        "status": "healthy",
        "version": "3.0.0",
        "database": "MySQL",
        "websocket_connections": connection_manager.get_connection_count(),
        "features": ["cameras", "faces", "detection", "notifications", "websockets"]
    }

# Endpoint raíz
@app.get("/")
async def root():
    """Información de la API"""
    return {
        "message": "API de Vigilancia - Sistema de Detección de Comportamientos",
        "version": "3.0.0",
        "docs": "/docs",
        "health": "/health",
        "websocket": "/ws/notifications",
        "features": {
            "camera_management": True,
            "detection_types": [
                "forzado_cerradura",
                "agresion_puerta",
                "escalado_ventana",
                "arrojamiento_objetos",
                "vista_prolongada"
            ],
            "real_time_notifications": True,
            "simulation": True
        },
        "endpoints": {
            "cameras": "/cameras",
            "detection": "/api/detection",
            "websocket": "/ws/notifications"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)