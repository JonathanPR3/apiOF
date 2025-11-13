"""
Endpoints REST para gestión de permisos de acceso a cámaras
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.middleware.auth_middleware import get_current_user, require_admin
from app.models.permission_models import (
    PermissionGrantRequest,
    PermissionGrantBatchRequest,
    PermissionResponse,
    UserWithPermissionsResponse,
    CameraWithPermissionsResponse,
    PermissionStatsResponse
)
from app.services.permission_service import PermissionService


permission_router = APIRouter(prefix="/permissions", tags=["Camera Permissions"])


@permission_router.post(
    "/grant",
    status_code=status.HTTP_201_CREATED,
    summary="Otorgar permiso de cámara a usuario",
    description="Otorga permiso a un usuario USER para acceder a una cámara específica. Solo ADMIN puede otorgar permisos.",
    responses={
        201: {
            "description": "Permiso otorgado exitosamente",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Permiso otorgado exitosamente",
                        "user_id": 5,
                        "camera_id": 10,
                        "granted_by": 1
                    }
                }
            }
        },
        400: {
            "description": "Solicitud inválida - Los ADMIN ya tienen acceso a todas las cámaras",
            "content": {
                "application/json": {
                    "example": {"detail": "Los administradores ya tienen acceso a todas las cámaras"}
                }
            }
        },
        403: {
            "description": "Acceso denegado - Solo ADMIN puede otorgar permisos",
            "content": {
                "application/json": {
                    "example": {"detail": "Solo los administradores pueden otorgar permisos de cámaras"}
                }
            }
        },
        404: {
            "description": "Usuario o cámara no encontrados en la organización",
            "content": {
                "application/json": {
                    "example": {"detail": "Usuario con ID 5 no encontrado en tu organización"}
                }
            }
        },
        409: {
            "description": "El permiso ya existe",
            "content": {
                "application/json": {
                    "example": {"detail": "El usuario 'Juan' ya tiene permiso para acceder a la cámara 'Entrada'"}
                }
            }
        },
        500: {
            "description": "Error interno del servidor",
            "content": {
                "application/json": {
                    "example": {"detail": "Error al otorgar permiso: database error"}
                }
            }
        }
    }
)
async def grant_permission(
    request: PermissionGrantRequest,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Otorgar permiso de acceso a cámara

    **Permisos requeridos:** ADMIN

    **Comportamiento:**
    - Solo los ADMIN pueden otorgar permisos
    - Solo se pueden otorgar permisos a usuarios USER (no a otros ADMIN)
    - El usuario y la cámara deben pertenecer a la misma organización
    - No se pueden crear permisos duplicados

    **Errores posibles:**
    - 400: Usuario objetivo es ADMIN (ya tienen acceso completo)
    - 403: Usuario autenticado no es ADMIN
    - 404: Usuario o cámara no encontrados
    - 409: El permiso ya existe
    - 500: Error al crear el permiso
    """
    permission = PermissionService.grant_permission(
        db=db,
        user_id=request.user_id,
        camera_id=request.camera_id,
        granted_by_user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return {
        "message": "Permiso otorgado exitosamente",
        "user_id": permission.user_id,
        "camera_id": permission.camera_id,
        "granted_by": permission.granted_by,
        "granted_at": permission.granted_at
    }


@permission_router.post(
    "/grant-batch",
    status_code=status.HTTP_200_OK,
    summary="Otorgar múltiples permisos a un usuario",
    description="Otorga acceso a múltiples cámaras a un usuario USER en una sola operación. Solo ADMIN.",
    responses={
        200: {
            "description": "Operación completada con resumen de resultados",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Operación completada. 3 permisos otorgados.",
                        "granted": [1, 2, 3],
                        "already_exists": [4],
                        "errors": [],
                        "total_processed": 4,
                        "total_granted": 3
                    }
                }
            }
        },
        403: {"description": "Solo ADMIN puede otorgar permisos"},
        404: {"description": "Usuario no encontrado"}
    }
)
async def grant_batch_permissions(
    request: PermissionGrantBatchRequest,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Otorgar múltiples permisos de cámaras a un usuario

    **Permisos requeridos:** ADMIN

    **Comportamiento:**
    - Procesa múltiples cámaras en una sola operación
    - Ignora permisos que ya existen (no genera error)
    - Devuelve resumen detallado de la operación
    - Continúa procesando aunque algunas cámaras fallen

    **Respuesta incluye:**
    - granted: IDs de cámaras con permiso otorgado exitosamente
    - already_exists: IDs de cámaras que ya tenían permiso
    - errors: Cámaras que no pudieron procesarse con el error
    - total_processed: Total de cámaras procesadas
    - total_granted: Total de permisos nuevos otorgados
    """
    result = PermissionService.grant_batch_permissions(
        db=db,
        user_id=request.user_id,
        camera_ids=request.camera_ids,
        granted_by_user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return result


@permission_router.delete(
    "/revoke",
    status_code=status.HTTP_200_OK,
    summary="Revocar permiso de cámara",
    description="Revoca el permiso de un usuario para acceder a una cámara. Solo ADMIN.",
    responses={
        200: {
            "description": "Permiso revocado exitosamente",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Permiso revocado exitosamente",
                        "user_id": 5,
                        "user_name": "Juan Pérez",
                        "camera_id": 10,
                        "camera_alias": "Cámara Entrada"
                    }
                }
            }
        },
        403: {"description": "Solo ADMIN puede revocar permisos"},
        404: {
            "description": "Usuario, cámara o permiso no encontrados",
            "content": {
                "application/json": {
                    "example": {"detail": "El usuario 'Juan' no tiene permiso para la cámara 'Entrada'"}
                }
            }
        },
        500: {"description": "Error al revocar el permiso"}
    }
)
async def revoke_permission(
    user_id: int,
    camera_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Revocar permiso de acceso a cámara

    **Permisos requeridos:** ADMIN

    **Parámetros query:**
    - user_id: ID del usuario al que se revocará el permiso
    - camera_id: ID de la cámara

    **Errores posibles:**
    - 403: Usuario autenticado no es ADMIN
    - 404: Usuario, cámara o permiso no encontrados
    - 500: Error al revocar
    """
    result = PermissionService.revoke_permission(
        db=db,
        user_id=user_id,
        camera_id=camera_id,
        revoked_by_user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return result


@permission_router.delete(
    "/revoke-all/{user_id}",
    status_code=status.HTTP_200_OK,
    summary="Revocar todos los permisos de un usuario",
    description="Revoca todos los permisos de cámaras de un usuario. Solo ADMIN.",
    responses={
        200: {
            "description": "Todos los permisos revocados",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Todos los permisos del usuario 'Juan' han sido revocados",
                        "user_id": 5,
                        "user_name": "Juan Pérez",
                        "revoked_count": 8
                    }
                }
            }
        },
        403: {"description": "Solo ADMIN puede revocar permisos"},
        404: {"description": "Usuario no encontrado"}
    }
)
async def revoke_all_user_permissions(
    user_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Revocar todos los permisos de cámaras de un usuario

    **Permisos requeridos:** ADMIN

    **Comportamiento:**
    - Elimina todos los permisos de cámaras del usuario
    - Útil cuando se quiere resetear los accesos de un usuario

    **Errores posibles:**
    - 403: Usuario autenticado no es ADMIN
    - 404: Usuario no encontrado
    - 500: Error al revocar permisos
    """
    result = PermissionService.revoke_all_user_permissions(
        db=db,
        user_id=user_id,
        revoked_by_user_id=current_user["user_id"],
        organization_id=current_user["organization_id"]
    )

    return result


@permission_router.get(
    "/user/{user_id}/cameras",
    response_model=UserWithPermissionsResponse,
    summary="Listar cámaras accesibles por usuario",
    description="Obtiene todas las cámaras a las que un usuario tiene acceso. ADMIN ven todas, USER solo las asignadas.",
    responses={
        200: {
            "description": "Lista de cámaras con acceso",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": 5,
                        "user_name": "Juan Pérez",
                        "user_email": "juan@example.com",
                        "role": "USER",
                        "cameras": [
                            {
                                "camera_id": 1,
                                "alias": "Cámara 1",
                                "location": "Entrada",
                                "granted_at": "2025-11-02T10:00:00"
                            }
                        ],
                        "total_cameras": 1
                    }
                }
            }
        },
        404: {"description": "Usuario no encontrado"}
    }
)
async def get_user_camera_permissions(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener cámaras accesibles por un usuario

    **Permisos requeridos:** ADMIN o USER (el propio usuario)

    **Comportamiento:**
    - Si el usuario es ADMIN: devuelve TODAS las cámaras de la organización
    - Si el usuario es USER: devuelve solo las cámaras con permiso explícito
    - Los usuarios solo pueden consultar sus propios permisos, salvo ADMIN

    **Errores posibles:**
    - 404: Usuario no encontrado en la organización
    """
    # Los usuarios regulares solo pueden ver sus propios permisos
    if current_user["role"] != "ADMIN" and current_user["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes consultar tus propios permisos"
        )

    cameras = PermissionService.get_user_camera_permissions(
        db=db,
        user_id=user_id,
        organization_id=current_user["organization_id"]
    )

    # Obtener información del usuario
    from app.database import User
    user = db.query(User).filter(User.id == user_id).first()

    cameras_list = []
    for camera in cameras:
        cameras_list.append({
            "camera_id": camera.id,
            "alias": camera.alias,
            "location": camera.location,
            "ip_address": camera.ip_address,
            "port": camera.port
        })

    # Mensaje si la lista está vacía
    message = None
    if len(cameras_list) == 0:
        if user.role.value == "ADMIN":
            message = "No hay cámaras disponibles. Agrega cámaras para comenzar."
        else:  # USER
            message = "No tienes permisos asignados. Espera a que un administrador te asigne acceso a cámaras."

    return UserWithPermissionsResponse(
        user_id=user.id,
        user_name=f"{user.name} {user.last_name or ''}".strip(),
        user_email=user.email,
        role=user.role.value,
        cameras=cameras_list,
        total_cameras=len(cameras_list),
        message=message
    )


@permission_router.get(
    "/camera/{camera_id}/users",
    response_model=CameraWithPermissionsResponse,
    summary="Listar usuarios con acceso a una cámara",
    description="Obtiene todos los usuarios que tienen acceso a una cámara específica. Solo ADMIN.",
    responses={
        200: {
            "description": "Lista de usuarios con acceso",
            "content": {
                "application/json": {
                    "example": {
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
                }
            }
        },
        403: {"description": "Solo ADMIN puede consultar esta información"},
        404: {"description": "Cámara no encontrada"}
    }
)
async def get_camera_users_with_access(
    camera_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Obtener usuarios con acceso a una cámara

    **Permisos requeridos:** ADMIN

    **Comportamiento:**
    - Devuelve lista de usuarios USER con permiso explícito
    - No incluye ADMIN (tienen acceso implícito a todas las cámaras)
    - Incluye información de quién otorgó el permiso y cuándo

    **Errores posibles:**
    - 403: Usuario autenticado no es ADMIN
    - 404: Cámara no encontrada
    """
    from app.database import Camera
    camera = db.query(Camera).filter(
        Camera.id == camera_id,
        Camera.organization_id == current_user["organization_id"]
    ).first()

    if not camera:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cámara con ID {camera_id} no encontrada"
        )

    users = PermissionService.get_camera_users_with_access(
        db=db,
        camera_id=camera_id,
        organization_id=current_user["organization_id"]
    )

    # Mensaje si la lista está vacía
    message = None
    if len(users) == 0:
        message = "No hay usuarios con acceso a esta cámara. Asigna permisos a usuarios para comenzar."

    return CameraWithPermissionsResponse(
        camera_id=camera.id,
        camera_alias=camera.alias,
        camera_location=camera.location,
        users=users,
        total_users=len(users),
        message=message
    )


@permission_router.get(
    "/stats",
    response_model=PermissionStatsResponse,
    summary="Estadísticas de permisos",
    description="Obtiene estadísticas generales sobre permisos de cámaras en la organización. Solo ADMIN.",
    responses={
        200: {
            "description": "Estadísticas de permisos",
            "content": {
                "application/json": {
                    "example": {
                        "organization_id": 1,
                        "total_cameras": 10,
                        "total_users": 15,
                        "total_permissions": 45,
                        "cameras_with_restrictions": 8,
                        "users_with_access": 12
                    }
                }
            }
        },
        403: {"description": "Solo ADMIN puede ver estadísticas"}
    }
)
async def get_permission_stats(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Obtener estadísticas de permisos de la organización

    **Permisos requeridos:** ADMIN

    **Información devuelta:**
    - Total de cámaras en la organización
    - Total de usuarios USER
    - Total de permisos otorgados
    - Cámaras con permisos específicos asignados
    - Usuarios con al menos un permiso

    **Errores posibles:**
    - 403: Usuario autenticado no es ADMIN
    """
    stats = PermissionService.get_permission_stats(
        db=db,
        organization_id=current_user["organization_id"]
    )

    return PermissionStatsResponse(**stats)


@permission_router.get(
    "/check-access",
    summary="Verificar acceso a cámara",
    description="Verifica si un usuario tiene acceso a una cámara específica.",
    responses={
        200: {
            "description": "Resultado de verificación",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": 5,
                        "camera_id": 10,
                        "has_access": True,
                        "reason": "Permiso explícito otorgado"
                    }
                }
            }
        }
    }
)
async def check_camera_access(
    user_id: int,
    camera_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Verificar si un usuario tiene acceso a una cámara

    **Permisos requeridos:** ADMIN o USER (el propio usuario)

    **Parámetros query:**
    - user_id: ID del usuario a verificar
    - camera_id: ID de la cámara

    **Comportamiento:**
    - ADMIN siempre tienen acceso
    - USER solo si tienen permiso explícito
    - Los usuarios solo pueden verificar su propio acceso, salvo ADMIN
    """
    # Los usuarios regulares solo pueden verificar su propio acceso
    if current_user["role"] != "ADMIN" and current_user["user_id"] != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo puedes verificar tu propio acceso"
        )

    has_access = PermissionService.check_user_has_camera_access(
        db=db,
        user_id=user_id,
        camera_id=camera_id,
        organization_id=current_user["organization_id"]
    )

    # Determinar razón
    from app.database import User
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        reason = "Usuario no encontrado"
    elif user.role.value == "ADMIN":
        reason = "Usuario es ADMIN (acceso completo)"
    elif has_access:
        reason = "Permiso explícito otorgado"
    else:
        reason = "No tiene permiso para esta cámara"

    return {
        "user_id": user_id,
        "camera_id": camera_id,
        "has_access": has_access,
        "reason": reason
    }
