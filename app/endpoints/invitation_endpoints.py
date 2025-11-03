"""
Endpoints de invitaciones - MySQL Version
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.services.invitation_service import InvitationService
from app.models.base_models import InvitationCreate, InvitationAcceptRequest, InvitationListResponse
from app.middleware.auth_middleware import get_current_user, require_admin

invitation_router = APIRouter(prefix="/invitations", tags=["Invitations"])


@invitation_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=dict
)
async def create_invitation(
    invitation_data: InvitationCreate,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Crea una invitación para unirse a la organización (solo Admin)
    
    **NO requiere email** - Se genera un link universal que cualquiera puede usar
    
    **Campos opcionales:**
    - expires_in_minutes: Minutos hasta que expire (default: 10, min: 5, max: 1440)
    
    **Retorna:**
    - invitation_link: Link para compartir
    - token: Token JWT
    - role: Siempre "USER"
    
    **Flujo de uso:**
    1. Admin genera link de invitación
    2. Admin comparte link (WhatsApp, Email, etc)
    3. Usuario abre link:
       - Si tiene sesión activa → POST /invitations/accept
       - Si no tiene cuenta → POST /auth/register → POST /invitations/accept
    
    **Códigos de respuesta:**
    - `201`: Invitación creada exitosamente
    - `401`: Token inválido o expirado
    - `403`: Usuario no es administrador
    - `500`: Error interno del servidor
    """
    try:
        invitation = InvitationService.create_invitation(
            db=db,
            admin_user_id=current_user['user_id'],
            organization_id=current_user['organization_id'],
            expires_in_minutes=invitation_data.expires_in_minutes
        )
        
        return invitation
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creando invitación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@invitation_router.get("/verify/{token}")
async def verify_invitation(token: str):
    """
    Verifica si un token de invitación es válido
    
    **Endpoint público** - No requiere autenticación
    
    Útil para que el usuario verifique la invitación antes de aceptarla
    o para mostrar información de la organización
    """
    try:
        invitation_info = InvitationService.verify_invitation_token(token)
        return invitation_info
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error verificando token: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token inválido o expirado"
        )

"""
@invitation_router.post("/accept")
async def accept_invitation(
    accept_data: InvitationAcceptRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    
    Acepta una invitación y vincula el usuario a la organización
    
    **Requiere autenticación** - El usuario debe estar logueado
    
    **Flujo:**
    1. Usuario debe tener cuenta y estar logueado
    2. Usuario llama a este endpoint con el token de invitación
    3. Sistema vincula usuario a la organización con rol USER
    
    **Si el usuario no tiene cuenta:**
    - Debe registrarse primero: POST /auth/register
    - Luego hacer login: POST /auth/login
    - Finalmente aceptar invitación: POST /invitations/accept
    
    **Códigos de respuesta:**
    - `200`: Invitación aceptada exitosamente
    - `400`: Token inválido, expirado, o usuario ya tiene organización
    - `401`: Usuario no autenticado
    - `404`: Invitación no encontrada
    
    try:
        result = InvitationService.accept_invitation(
            db=db,
            token=accept_data.token,
            user_id=current_user['user_id']
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error aceptando invitación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )
"""

@invitation_router.get("", response_model=InvitationListResponse)
async def list_invitations(
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Lista todas las invitaciones de la organización (solo Admin)

    Muestra invitaciones: pendientes, aceptadas, expiradas y revocadas
    """
    try:
        invitations = InvitationService.list_invitations(
            db=db,
            organization_id=current_user['organization_id']
        )

        # Mensaje si la lista está vacía
        message = None
        if len(invitations) == 0:
            message = "No hay invitaciones. Crea una invitación para que otros usuarios puedan unirse a tu organización."

        return InvitationListResponse(
            invitations=invitations,
            total=len(invitations),
            organization_id=current_user['organization_id'],
            message=message
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"Error listando invitaciones: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@invitation_router.delete("/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    invitation_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Revoca una invitación pendiente (solo Admin)
    
    Solo se pueden revocar invitaciones en estado PENDING
    
    **Códigos de respuesta:**
    - `204`: Invitación revocada exitosamente
    - `400`: La invitación no está pendiente
    - `401`: Token inválido o expirado
    - `403`: Usuario no es administrador
    - `404`: Invitación no encontrada
    """
    try:
        InvitationService.revoke_invitation(
            db=db,
            invitation_id=invitation_id,
            organization_id=current_user['organization_id']
        )
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error revocando invitación: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )