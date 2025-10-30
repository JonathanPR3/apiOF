"""
FastAPI - Aplicación Principal con MySQL
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from endpoints import auth_router, users_router
from invitation_endpoints import invitation_router
from join_request_endpoints import join_request_router
from organization_endpoints import organization_router
from database import create_tables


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
    description="API para sistema de vigilancia con reconocimiento facial",
    version="2.0.0",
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

# Endpoint de salud
@app.get("/health")
async def health_check():
    """Verificar estado de la API"""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "database": "MySQL"
    }

# Endpoint raíz
@app.get("/")
async def root():
    """Información de la API"""
    return {
        "message": "API de Vigilancia - MySQL",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)