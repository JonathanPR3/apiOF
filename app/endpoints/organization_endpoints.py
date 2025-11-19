"""
Endpoints de organizaciones
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.services.organization_service import OrganizationService
from app.services.notification_service import get_notification_manager
from app.middleware.auth_middleware import get_current_user, require_admin

organization_router = APIRouter(prefix="/organizations", tags=["Organizations"])


class TransferOwnershipRequest(BaseModel):
    new_admin_user_id: int


@organization_router.get("/my-organization")
async def get_my_organization(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtiene información de la organización del usuario actual
    """
    try:
        org_info = OrganizationService.get_my_organization(
            db=db,
            user_id=current_user['user_id']
        )
        return org_info
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error obteniendo organización: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@organization_router.post("/transfer-ownership")
async def transfer_ownership(
    transfer_data: TransferOwnershipRequest,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Transfiere la administración de tu organización a otro usuario

    Solo el ADMIN actual puede hacer esto.
    El nuevo admin debe ser un usuario de la misma organización.
    Se creará automáticamente una nueva organización para ti.
    """
    try:
        result = OrganizationService.transfer_ownership(
            db=db,
            current_user_id=current_user['user_id'],
            new_admin_user_id=transfer_data.new_admin_user_id
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error transfiriendo administración: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@organization_router.delete("/users/{user_id}", status_code=status.HTTP_200_OK)
async def remove_user(
    user_id: int,
    current_user: dict = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Remover un usuario de la organización (solo Admin)

    Si el usuario tenía una organización original como ADMIN,
    se recuperará automáticamente y será reactivada.

    No se puede remover a un ADMIN. Primero debe transferir su administración.
    """
    try:
        # Guardar info de organización antes de remover
        organization_id = current_user.get('organization_id')

        result = OrganizationService.remove_user(
            db=db,
            admin_user_id=current_user['user_id'],
            user_id_to_remove=user_id
        )

        # Enviar notificación WebSocket al usuario removido
        if organization_id:
            import asyncio
            notification_manager = get_notification_manager()

            # Obtener nombre de organización del resultado
            org_name = result.get('organization_name', 'la organización')

            asyncio.create_task(
                notification_manager.notify_user_removed(
                    user_id=user_id,
                    organization_id=organization_id,
                    organization_name=org_name
                )
            )

        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error removiendo usuario: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )


@organization_router.post("/leave", status_code=status.HTTP_200_OK)
async def leave_organization(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Salirse de tu organización actual

    Si tenías una organización original como ADMIN,
    se recuperará automáticamente y será reactivada.

    No puedes salirte si eres ADMIN. Primero transfiere tu administración.
    """
    try:
        result = OrganizationService.leave_organization(
            db=db,
            user_id=current_user['user_id']
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error saliendo de organización: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno del servidor"
        )