"""
Endpoints de solicitudes de unión (Join Requests) - MySQL Version
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.services.join_request_service import JoinRequestService
from app.services.notification_service import get_notification_manager
from app.models.base_models import JoinRequestCreate, JoinRequestReview, JoinRequestListResponse
from app.middleware.auth_middleware import get_current_user, require_admin

join_request_router = APIRouter(prefix="/join-requests", tags=["Join Requests"])


@join_request_router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED
)
async def create_join_request(
    request_data: JoinRequestCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Crea una solicitud para unirse a una organización usando token de invitación
    
    El usuario debe estar autenticado pero **no debe pertenecer a ninguna organización**
    
    **Campos requeridos:**
    - invitation_token: Token de la invitación recibida
    
    **Campos opcionales:**
    - message: Mensaje para los administradores (máx. 500 caracteres)
    
    **Flujo:**
    1. Usuario recibe link de invitación
    2. Si no tiene cuenta → se registra
    3. Usuario abre la app con el token
    4. Usuario crea join request con el token
    5. Admin revisa y aprueba/rechaza
    
    **Códigos de respuesta:**
    - `201`: Solicitud creada exitosamente
    - `400`: Usuario ya tiene organización o ya tiene solicitud pendiente
    - `401`: Usuario no autenticado
    - `404`: Token de invitación inválido o expirado
    """
    try:
        request = JoinRequestService.create_join_request(
            db=db,
            invitation_token=request_data.invitation_token,
            user_id=current_user['user_id'],
            message=request_data.message
        )
        
        return request
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creando solicitud: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@join_request_router.get("/my-requests", response_model=JoinRequestListResponse)
async def get_my_requests(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtiene todas las solicitudes del usuario actual

    Muestra el historial completo: pendientes, aprobadas y rechazadas
    """
    try:
        requests = JoinRequestService.get_my_requests(
            db=db,
            user_id=current_user['user_id']
        )

        # Mensaje si la lista está vacía
        message = None
        if len(requests) == 0:
            message = "No tienes solicitudes de unión. Crea una solicitud usando un token de invitación para unirte a una organización."

        return JoinRequestListResponse(
            requests=requests,
            total=len(requests),
            message=message
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error obteniendo solicitudes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@join_request_router.get("/pending", response_model=JoinRequestListResponse)
async def list_pending_requests(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Lista solicitudes pendientes de la organización (solo Admin)

    Muestra solo las solicitudes que están esperando revisión
    """
    try:
        if not current_user.get('organization_id'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debes pertenecer a una organización"
            )

        requests = JoinRequestService.list_pending_requests(
            db=db,
            organization_id=current_user['organization_id']
        )

        # Mensaje si la lista está vacía
        message = None
        if len(requests) == 0:
            message = "No hay solicitudes pendientes. Las solicitudes de nuevos usuarios aparecerán aquí."

        return JoinRequestListResponse(
            requests=requests,
            total=len(requests),
            message=message
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error listando solicitudes pendientes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@join_request_router.get("/all", response_model=JoinRequestListResponse)
async def list_all_requests(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Lista TODAS las solicitudes de la organización (solo Admin)

    Incluye pendientes, aprobadas y rechazadas
    """
    try:
        if not current_user.get('organization_id'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debes pertenecer a una organización"
            )

        requests = JoinRequestService.list_all_requests(
            db=db,
            organization_id=current_user['organization_id']
        )

        # Mensaje si la lista está vacía
        message = None
        if len(requests) == 0:
            message = "No hay solicitudes de unión. El historial de solicitudes aparecerá aquí."

        return JoinRequestListResponse(
            requests=requests,
            total=len(requests),
            message=message
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error listando todas las solicitudes: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@join_request_router.post("/{request_id}/review", response_model=dict)
async def review_join_request(
    request_id: int,
    review: JoinRequestReview,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Aprobar o rechazar una solicitud de unión (solo Admin)
    
    **Campos requeridos:**
    - approved: true para aprobar, false para rechazar
    
    **Campos opcionales:**
    - admin_notes: Notas del administrador (máx. 500 caracteres)
    
    **Códigos de respuesta:**
    - `200`: Solicitud revisada exitosamente
    - `400`: Solicitud ya fue revisada o usuario ya tiene organización
    - `401`: Token inválido o expirado
    - `403`: Usuario no es administrador
    - `404`: Solicitud no encontrada
    
    **Nota:** Si se aprueba, el usuario será automáticamente vinculado a la organización con rol USER
    """
    try:
        result = JoinRequestService.review_request(
            db=db,
            request_id=request_id,
            approved=review.approved,
            admin_user_id=current_user['user_id'],
            admin_notes=review.admin_notes
        )

        # Si se aprobó, enviar notificación WebSocket al usuario
        if review.approved:
            import asyncio
            notification_manager = get_notification_manager()

            # Crear tarea asíncrona para enviar notificación
            asyncio.create_task(
                notification_manager.notify_join_request_approved(
                    user_id=result['user_id'],
                    organization_id=result['organization_id'],
                    organization_name=result.get('organization_name', 'la organización')
                )
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error revisando solicitud: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )