"""
Endpoints REST para gestión de cámaras RTSP
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.middleware.auth_middleware import get_current_user, require_admin
from app.models.camera_models import (
    CameraCreate,
    CameraUpdate,
    CameraResponse,
    CameraListResponse
)
from app.services.camera_service import CameraService


camera_router = APIRouter(prefix="/cameras", tags=["Cameras"])


@camera_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CameraResponse,
    summary="Crear nueva cámara",
    description="Crea una nueva cámara RTSP. Solo ADMIN puede crear cámaras."
)
async def create_camera(
    camera_data: CameraCreate,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Crear una nueva cámara RTSP

    **Permisos requeridos:** ADMIN

    **Validaciones:**
    - El alias debe ser único dentro de la organización
    - La IP debe ser válida (IPv4 o IPv6)
    - El puerto debe estar entre 1 y 65535
    - La cámara se asocia automáticamente a la organización del usuario

    **Errores posibles:**
    - 400: Datos inválidos (IP o puerto)
    - 403: Usuario no es ADMIN
    - 409: Alias duplicado en la organización
    - 500: Error interno al crear
    """
    camera = CameraService.create_camera(
        db=db,
        camera_data=camera_data,
        user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return camera


@camera_router.get(
    "",
    response_model=CameraListResponse,
    summary="Listar cámaras",
    description="Obtiene las cámaras según permisos. ADMIN ve todas, USER solo las asignadas."
)
async def get_cameras(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener cámaras según permisos del usuario

    **Permisos requeridos:** ADMIN o USER

    **Comportamiento:**
    - ADMIN: Devuelve TODAS las cámaras de la organización
    - USER: Devuelve solo las cámaras con permiso explícito asignado
    - Ordenadas por fecha de creación (más recientes primero)

    **Respuesta:**
    - Lista de cámaras con metadatos (total, organization_id)
    """
    cameras = CameraService.get_cameras(
        db=db,
        organization_id=current_user["organization_id"],
        user_id=current_user["user_id"],
        user_role=current_user["role"]
    )

    # Convertir objetos Camera de SQLAlchemy a CameraResponse Pydantic
    camera_responses = [CameraResponse.model_validate(camera) for camera in cameras]

    # Mensaje si la lista está vacía
    message = None
    if len(camera_responses) == 0:
        if current_user["role"] == "ADMIN":
            message = "Por el momento no tienes cámaras. Agrega una nueva cámara para comenzar."
        else:  # USER
            message = "No tienes cámaras asignadas. Espera a que un administrador te asigne permisos."

    return CameraListResponse(
        cameras=camera_responses,
        total=len(camera_responses),
        organization_id=current_user["organization_id"],
        message=message
    )


@camera_router.get(
    "/{camera_id}",
    response_model=CameraResponse,
    summary="Obtener cámara por ID",
    description="Obtiene una cámara específica por ID. ADMIN accede a todas, USER solo con permiso."
)
async def get_camera_by_id(
    camera_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener una cámara por ID

    **Permisos requeridos:** ADMIN o USER (con permiso explícito)

    **Validaciones:**
    - La cámara debe existir
    - La cámara debe pertenecer a la organización del usuario
    - USER debe tener permiso explícito (ADMIN accede a todas)

    **Errores posibles:**
    - 403: Usuario USER sin permiso para esta cámara
    - 404: Cámara no encontrada o no pertenece a la organización
    """
    camera = CameraService.get_camera_by_id(
        db=db,
        camera_id=camera_id,
        organization_id=current_user["organization_id"],
        user_id=current_user["user_id"],
        user_role=current_user["role"]
    )

    return camera


@camera_router.put(
    "/{camera_id}",
    response_model=CameraResponse,
    summary="Actualizar cámara",
    description="Actualiza una cámara existente. Solo ADMIN puede actualizar."
)
async def update_camera(
    camera_id: int,
    camera_data: CameraUpdate,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Actualizar una cámara existente

    **Permisos requeridos:** ADMIN

    **Validaciones:**
    - La cámara debe existir y pertenecer a la organización
    - Si se cambia el alias, debe ser único en la organización
    - Si se cambia la IP, debe ser válida
    - Si se cambia el puerto, debe estar en rango válido

    **Errores posibles:**
    - 400: Datos inválidos (IP o puerto)
    - 403: Usuario no es ADMIN
    - 404: Cámara no encontrada
    - 409: Nuevo alias ya existe en la organización
    - 500: Error interno al actualizar
    """
    camera = CameraService.update_camera(
        db=db,
        camera_id=camera_id,
        camera_data=camera_data,
        user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return camera


@camera_router.delete(
    "/{camera_id}",
    status_code=status.HTTP_200_OK,
    summary="Eliminar cámara",
    description="Elimina una cámara. Solo ADMIN puede eliminar."
)
async def delete_camera(
    camera_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Eliminar una cámara

    **Permisos requeridos:** ADMIN

    **Validaciones:**
    - La cámara debe existir
    - La cámara debe pertenecer a la organización del usuario

    **Errores posibles:**
    - 403: Usuario no es ADMIN
    - 404: Cámara no encontrada o no pertenece a la organización
    - 500: Error interno al eliminar

    **Respuesta:**
    - Mensaje de confirmación con ID y alias de la cámara eliminada
    """
    result = CameraService.delete_camera(
        db=db,
        camera_id=camera_id,
        user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return result


@camera_router.get(
    "/{camera_id}/test-connection",
    summary="Probar conexión con cámara",
    description="Prueba la conexión RTSP con la cámara. Disponible para ADMIN."
)
async def test_camera_connection(
    camera_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Probar conexión RTSP con la cámara

    **Permisos requeridos:** ADMIN

    **Funcionalidad:**
    - Verifica que la cámara existe en la organización
    - Intenta conectar a la URL RTSP configurada
    - Devuelve estado de la conexión

    **Nota:** Esta es una funcionalidad básica. En producción deberías
    implementar un test real de conexión RTSP usando librerías como OpenCV o ffmpeg.

    **Errores posibles:**
    - 403: Usuario no es ADMIN
    - 404: Cámara no encontrada
    """
    # Verificar que la cámara existe
    camera = CameraService.get_camera_by_id(
        db=db,
        camera_id=camera_id,
        organization_id=current_user["organization_id"]
    )

    # TODO: Implementar test real de conexión RTSP
    # Aquí deberías usar OpenCV o ffmpeg para probar la conexión
    # Por ahora, solo verificamos que los datos estén presentes

    if not camera.rtsp_url and not (camera.ip_address and camera.port):
        return {
            "camera_id": camera_id,
            "alias": camera.alias,
            "status": "error",
            "message": "URL RTSP no configurada. Necesitas ip_address y port como mínimo."
        }

    # Construir URL RTSP si no está definida
    rtsp_url = camera.rtsp_url
    if not rtsp_url:
        auth = ""
        if camera.username and camera.password:
            auth = f"{camera.username}:{camera.password}@"
        rtsp_url = f"rtsp://{auth}{camera.ip_address}:{camera.port}/stream"

    return {
        "camera_id": camera_id,
        "alias": camera.alias,
        "rtsp_url": rtsp_url,
        "status": "pending",
        "message": "URL RTSP construida. Implementa test de conexión real usando OpenCV o ffmpeg."
    }


@camera_router.get(
    "/stats/summary",
    summary="Estadísticas de cámaras",
    description="Obtiene estadísticas sobre las cámaras de la organización"
)
async def get_cameras_stats(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener estadísticas de cámaras de la organización

    **Permisos requeridos:** ADMIN o USER

    **Información devuelta:**
    - Total de cámaras
    - Cámaras por ubicación (si está definida)
    - ID de la organización
    """
    cameras = CameraService.get_cameras(
        db=db,
        organization_id=current_user["organization_id"]
    )

    # Agrupar por ubicación
    by_location = {}
    for camera in cameras:
        location = camera.location or "Sin ubicación"
        if location not in by_location:
            by_location[location] = 0
        by_location[location] += 1

    return {
        "organization_id": current_user["organization_id"],
        "total_cameras": len(cameras),
        "cameras_by_location": by_location
    }
