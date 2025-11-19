"""
Servicio de gestión de solicitudes de unión (Join Requests) - MySQL Version
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List
from datetime import datetime
from fastapi import HTTPException, status

from app.database import User, Organization, JoinRequest, JoinRequestStatus, UserRole, Invitation, InvitationStatus, Camera


class JoinRequestService:
    """Servicio para gestión de solicitudes de unión"""
    
    @staticmethod
    def create_join_request(
        db: Session,
        invitation_token: str,
        user_id: int,
        message: Optional[str] = None
    ) -> dict:
        """
        Crea una solicitud de unión usando el token de invitación
        El usuario ya debe estar autenticado
        """
        # Importar servicio de invitaciones
        from app.services.invitation_service import InvitationService
        
        # Verificar que la invitación sea válida
        invitation_data = InvitationService.get_invitation_by_token(db, invitation_token)
        
        if not invitation_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitación no encontrada"
            )
        
        organization_id = invitation_data['organization_id']
        
        # Verificar que el usuario existe
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Verificar que la organización existe
        organization = db.query(Organization).filter(
            Organization.id == organization_id
        ).first()
        
        if not organization:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organización no encontrada"
            )
        
        # Verificar que no tenga una solicitud pendiente para esta organización
        existing_request = db.query(JoinRequest).filter(
            and_(
                JoinRequest.user_id == user_id,
                JoinRequest.organization_id == organization_id,
                JoinRequest.status == JoinRequestStatus.PENDING
            )
        ).first()

        if existing_request:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya tienes una solicitud pendiente para esta organización"
            )

        # VALIDAR SI EL USUARIO ES ADMIN CON USUARIOS EN SU ORG
        if user.role == UserRole.ADMIN and user.organization_id:
            users_in_org = db.query(User).filter(
                User.organization_id == user.organization_id
            ).all()

            cameras_in_org = db.query(Camera).filter(
                Camera.organization_id == user.organization_id
            ).count()

            # Si hay más usuarios además de él
            if len(users_in_org) > 1:
                # Retornar info para que el front muestre el modal
                other_users = [
                    {
                        'user_id': u.id,
                        'name': f"{u.name} {u.last_name or ''}".strip(),
                        'email': u.email,
                        'role': u.role.value
                    }
                    for u in users_in_org if u.id != user.id
                ]

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        'error': 'admin_has_organization',
                        'message': 'Eres administrador de una organización con otros miembros. Debes transferir la administración antes de solicitar unirte a otra organización.',
                        'organization': {
                            'id': user.organization_id,
                            'user_count': len(users_in_org),
                            'camera_count': cameras_in_org
                        },
                        'available_users': other_users,
                        'action_required': 'transfer_ownership',
                        'transfer_endpoint': '/organizations/transfer-ownership'
                    }
                )

        # Crear solicitud
        now = datetime.utcnow()
        
        new_request = JoinRequest(
            user_id=user_id,
            organization_id=organization_id,
            status=JoinRequestStatus.PENDING,
            message=message,
            created_at=now,
            invitation_token=invitation_token  # Guardar el token usado
        )
        
        db.add(new_request)
        db.commit()
        db.refresh(new_request)
        
        return {
            'id': new_request.id,
            'user_id': new_request.user_id,
            'user_email': user.email,
            'user_name': f"{user.name} {user.last_name or ''}".strip(),
            'organization_id': new_request.organization_id,
            'organization_name': organization.name,
            'status': new_request.status.value,
            'message': new_request.message,
            'created_at': new_request.created_at.isoformat(),
            'reviewed_at': None,
            'reviewed_by': None,
            'admin_notes': None
        }
    
    @staticmethod
    def get_my_requests(db: Session, user_id: int) -> List[dict]:
        """Obtiene todas las solicitudes del usuario actual"""
        requests = db.query(JoinRequest).filter(
            JoinRequest.user_id == user_id
        ).order_by(JoinRequest.created_at.desc()).all()
        
        result = []
        for req in requests:
            # Obtener información de la organización
            organization = db.query(Organization).filter(
                Organization.id == req.organization_id
            ).first()
            
            # Obtener información del usuario
            user = db.query(User).filter(User.id == req.user_id).first()
            
            # Obtener información del revisor si existe
            reviewed_by_info = None
            if req.reviewed_by_user_id:
                reviewed_by = db.query(User).filter(
                    User.id == req.reviewed_by_user_id
                ).first()
                if reviewed_by:
                    reviewed_by_info = {
                        'user_id': reviewed_by.id,
                        'email': reviewed_by.email,
                        'name': reviewed_by.name
                    }
            
            result.append({
                'id': req.id,
                'user_id': req.user_id,
                'user_email': user.email if user else 'Desconocido',
                'user_name': f"{user.name} {user.last_name or ''}".strip() if user else 'Desconocido',
                'organization_id': req.organization_id,
                'organization_name': organization.name if organization else 'Desconocida',
                'status': req.status.value,
                'message': req.message,
                'created_at': req.created_at.isoformat(),
                'reviewed_at': req.reviewed_at.isoformat() if req.reviewed_at else None,
                'reviewed_by': reviewed_by_info,
                'admin_notes': req.admin_notes
            })
        
        return result
    
    @staticmethod
    def list_pending_requests(db: Session, organization_id: int) -> List[dict]:
        """Lista solicitudes pendientes de la organización (solo Admin)"""
        requests = db.query(JoinRequest).filter(
            and_(
                JoinRequest.organization_id == organization_id,
                JoinRequest.status == JoinRequestStatus.PENDING
            )
        ).order_by(JoinRequest.created_at.desc()).all()
        
        result = []
        for req in requests:
            # Obtener información del usuario que solicita
            user = db.query(User).filter(User.id == req.user_id).first()
            
            # Obtener información de la organización
            organization = db.query(Organization).filter(
                Organization.id == req.organization_id
            ).first()
            
            if user:  # Solo incluir si el usuario existe
                result.append({
                    'id': req.id,
                    'user_id': req.user_id,
                    'user_email': user.email,
                    'user_name': f"{user.name} {user.last_name or ''}".strip(),
                    'organization_id': req.organization_id,
                    'organization_name': organization.name if organization else 'Desconocida',
                    'status': req.status.value,
                    'message': req.message,
                    'created_at': req.created_at.isoformat(),
                    'reviewed_at': None,
                    'reviewed_by': None,
                    'admin_notes': None
                })
        
        return result
    
    @staticmethod
    def review_request(
        db: Session,
        request_id: int,
        approved: bool,
        admin_user_id: int,
        admin_notes: Optional[str] = None
    ) -> dict:
        """
        Admin aprueba o rechaza una solicitud de unión
        Si aprueba, el usuario se une automáticamente a la organización
        """
        # Obtener la solicitud
        request = db.query(JoinRequest).filter(
            JoinRequest.id == request_id
        ).first()
        
        if not request:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Solicitud no encontrada"
            )
        
        # Verificar que esté pendiente
        if request.status != JoinRequestStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Esta solicitud ya fue {request.status.value}"
            )
        
        # Obtener usuario
        user = db.query(User).filter(User.id == request.user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Obtener organización
        organization = db.query(Organization).filter(
            Organization.id == request.organization_id
        ).first()
        
        # Obtener admin que revisa
        admin_user = db.query(User).filter(User.id == admin_user_id).first()
        
        now = datetime.utcnow()
        
        # Actualizar solicitud
        if approved:
            request.status = JoinRequestStatus.APPROVED

            # Guardar info anterior
            old_org_id = user.organization_id
            old_role = user.role

            # PRIMERO: Vincular usuario a nueva organización
            user.organization_id = request.organization_id
            user.role = UserRole.USER

            # DESPUÉS: Si tenía organización anterior y era ADMIN, desactivar su org
            # original_organization_id ya fue establecido durante el registro y NO debe cambiar
            if old_org_id and old_role == UserRole.ADMIN:
                old_org = db.query(Organization).filter(Organization.id == old_org_id).first()
                if old_org:
                    # Cuando un ADMIN deja su organización, se desactiva
                    old_org.is_active = 0
            
            # Marcar invitación como aceptada usando el token JWT
            if hasattr(request, 'invitation_token') and request.invitation_token:
                try:
                    from app.services.invitation_service import InvitationService
                    
                    payload = InvitationService._verify_token(request.invitation_token)
                    invitation_id = payload.get('invitation_id')
                    
                    if invitation_id:
                        invitation = db.query(Invitation).filter(
                            Invitation.id == invitation_id
                        ).first()
                        
                        if invitation:
                            invitation.status = InvitationStatus.ACCEPTED
                            invitation.used_at = now
                            invitation.used_by_user_id = user.id
                            invitation.invitee_email = user.email
                except Exception as e:
                    print(f"⚠️ No se pudo actualizar invitación: {e}")
            
        else:
            request.status = JoinRequestStatus.REJECTED
        
        request.reviewed_at = now
        request.reviewed_by_user_id = admin_user_id
        request.admin_notes = admin_notes
        
        db.commit()
        db.refresh(request)
        db.refresh(user)
        
        return {
            'id': request.id,
            'user_id': request.user_id,
            'user_email': user.email,
            'user_name': f"{user.name} {user.last_name or ''}".strip(),
            'organization_id': request.organization_id,
            'organization_name': organization.name if organization else 'Desconocida',
            'status': request.status.value,
            'message': request.message,
            'created_at': request.created_at.isoformat(),
            'reviewed_at': request.reviewed_at.isoformat(),
            'reviewed_by': {
                'user_id': admin_user.id,
                'email': admin_user.email,
                'name': admin_user.name
            } if admin_user else None,
            'admin_notes': request.admin_notes
        }
    
    @staticmethod
    def list_all_requests(db: Session, organization_id: int) -> List[dict]:
        """Lista todas las solicitudes de la organización (Admin)"""
        requests = db.query(JoinRequest).filter(
            JoinRequest.organization_id == organization_id
        ).order_by(JoinRequest.created_at.desc()).all()
        
        result = []
        for req in requests:
            # Obtener información del usuario
            user = db.query(User).filter(User.id == req.user_id).first()
            
            # Obtener información de la organización
            organization = db.query(Organization).filter(
                Organization.id == req.organization_id
            ).first()
            
            # Obtener información del revisor si existe
            reviewed_by_info = None
            if req.reviewed_by_user_id:
                reviewed_by = db.query(User).filter(
                    User.id == req.reviewed_by_user_id
                ).first()
                if reviewed_by:
                    reviewed_by_info = {
                        'user_id': reviewed_by.id,
                        'email': reviewed_by.email,
                        'name': reviewed_by.name
                    }
            
            if user:  # Solo incluir si el usuario existe
                result.append({
                    'id': req.id,
                    'user_id': req.user_id,
                    'user_email': user.email,
                    'user_name': f"{user.name} {user.last_name or ''}".strip(),
                    'organization_id': req.organization_id,
                    'organization_name': organization.name if organization else 'Desconocida',
                    'status': req.status.value,
                    'message': req.message,
                    'created_at': req.created_at.isoformat(),
                    'reviewed_at': req.reviewed_at.isoformat() if req.reviewed_at else None,
                    'reviewed_by': reviewed_by_info,
                    'admin_notes': req.admin_notes
                })
        
        return result