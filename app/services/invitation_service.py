"""
Servicio de gestión de invitaciones - MySQL Version
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import HTTPException, status
import secrets
import hashlib
import jwt as pyjwt
import os

from app.database import User, Organization, UserRole, Invitation, InvitationStatus

# Configuración JWT para invitaciones
INVITATION_JWT_SECRET = os.getenv('INVITATION_JWT_SECRET', 'change-this-invitation-secret-in-production')
INVITATION_ALGORITHM = "HS256"
DEFAULT_INVITATION_EXPIRE_MINUTES = 10


class InvitationService:
    """Servicio para gestión de invitaciones"""
    
    @staticmethod
    def _generate_secure_token(
        invitation_id: int,
        organization_id: int,
        role: str,
        expires_at: datetime
    ) -> str:
        """Genera un token JWT firmado para la invitación"""
        from datetime import timezone
        
        now = datetime.now(timezone.utc)
        
        payload = {
            'invitation_id': invitation_id,
            'organization_id': organization_id,
            'role': role,
            'exp': int(expires_at.timestamp()),
            'iat': int(now.timestamp()),
            'jti': secrets.token_urlsafe(16),
            'type': 'invitation'
        }
        
        token = pyjwt.encode(payload, INVITATION_JWT_SECRET, algorithm=INVITATION_ALGORITHM)
        return token
    
    @staticmethod
    def _hash_token(token: str) -> str:
        """Genera hash del token para almacenar en DB"""
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        print(f"🔍 DEBUG - Generando hash del token:")
        print(f"   Token (primeros 50): {token[:50]}...")
        print(f"   Hash: {token_hash}")
        return token_hash
    
    @staticmethod
    def _verify_token(token: str) -> dict:
        """Verifica y decodifica el token JWT"""
        try:
            payload = pyjwt.decode(token, INVITATION_JWT_SECRET, algorithms=[INVITATION_ALGORITHM])
            
            if payload.get('type') != 'invitation':
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Token inválido"
                )
            
            return payload
            
        except pyjwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El token de invitación ha expirado"
            )
        except pyjwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token de invitación inválido"
            )
    
    @staticmethod
    def create_invitation(
        db: Session,
        admin_user_id: int,
        organization_id: int,
        expires_in_minutes: int = DEFAULT_INVITATION_EXPIRE_MINUTES
    ) -> dict:
        """
        Crea una invitación UNIVERSAL (sin email específico)
        El token sirve para cualquier usuario que lo use
        """
        now = datetime.utcnow()
        expires_at = now + timedelta(minutes=expires_in_minutes)
        
        print(f"Creando invitación para org_id: {organization_id}")
        
        # Crear invitación
        new_invitation = Invitation(
            invitee_email=None,
            role="USER",
            organization_id=organization_id,
            invited_by_user_id=admin_user_id,
            status=InvitationStatus.PENDING,
            created_at=now,
            expires_at=expires_at,
            token_hash=""  # String vacío porque la columna es NOT NULL
        )
        
        db.add(new_invitation)
        db.flush()  # Para obtener el ID
        
        print(f"Invitación creada con ID: {new_invitation.id}")
        
        # Generar token JWT con el ID de la invitación
        token = InvitationService._generate_secure_token(
            new_invitation.id,
            organization_id,
            "USER",
            expires_at
        )
        
        print(f"Token generado: {token[:50]}...")
        
        db.commit()
        db.refresh(new_invitation)
        
        # Obtener nombre de organización
        organization = db.query(Organization).filter(
            Organization.id == organization_id
        ).first()
        
        # URL base desde variable de entorno
        # Para desarrollo web: APP_BASE_URL=http://localhost:PORT/#
        # Para producción móvil: APP_BASE_URL=ssimei://accept-invite
        app_base_url = os.getenv('APP_BASE_URL', 'ssimei://accept-invite')

        # Generar link con el formato correcto
        if app_base_url.startswith('ssimei://'):
            # Deep link móvil: ssimei://accept-invite?token=XXX
            invitation_link = f"{app_base_url}?token={token}"
        elif app_base_url.endswith('#'):
            # Web con hash routing: http://localhost:54321/#/accept-invite?token=XXX
            invitation_link = f"{app_base_url}/accept-invite?token={token}"
        else:
            # Web sin hash o HTTPS universal links
            invitation_link = f"{app_base_url}/accept-invite?token={token}"

        return {
            'invitation_id': new_invitation.id,
            'role': 'USER',
            'organization_id': new_invitation.organization_id,
            'organization_name': organization.name if organization else 'Desconocida',
            'token': token,
            'invitation_link': invitation_link,
            'status': new_invitation.status.value,
            'created_at': new_invitation.created_at.isoformat(),
            'expires_at': new_invitation.expires_at.isoformat()
        }
    
    @staticmethod
    def verify_invitation_token(token: str) -> dict:
        """Verifica un token de invitación y retorna su información"""
        payload = InvitationService._verify_token(token)
        
        return {
            'valid': True,
            'invitation_id': payload['invitation_id'],
            'role': payload['role'],
            'organization_id': payload['organization_id'],
            'expires_at': datetime.fromtimestamp(payload['exp']).isoformat()
        }
    
    @staticmethod
    def get_invitation_by_token(db: Session, token: str) -> Optional[dict]:
        """Obtiene una invitación por su token y verifica su validez"""
        
        print(f"\nVERIFICANDO TOKEN:")
        print(f"   Token recibido (primeros 50): {token[:50]}...")
        
        # Verificar y decodificar token JWT
        payload = InvitationService._verify_token(token)
        invitation_id = payload['invitation_id']
        
        print(f"Token JWT válido. Invitation ID: {invitation_id}")
        
        # Buscar invitación
        invitation = db.query(Invitation).filter(
            Invitation.id == invitation_id
        ).first()
        
        if not invitation:
            print(f"Invitación {invitation_id} NO encontrada en BD")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitación no encontrada"
            )
        
        print(f"Invitación encontrada en BD")
        
        # Verificar que el organization_id del token coincida con la invitación
        if invitation.organization_id != payload['organization_id']:
            print(f"Organization ID no coincide")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Token de invitación inválido"
            )
        
        print(f"Organization ID coincide")
        
        # Verificar estado
        if invitation.status != InvitationStatus.PENDING:
            print(f"❌ Estado incorrecto: {invitation.status.value}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Esta invitación ya fue {invitation.status.value}"
            )
        
        print(f"✅ Estado válido: PENDING")
        
        # Verificar expiración
        if datetime.utcnow() > invitation.expires_at:
            print(f"Token expirado")
            invitation.status = InvitationStatus.EXPIRED
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Esta invitación ha expirado"
            )
        
        print(f"Token no expirado")
        
        # Obtener información de la organización
        organization = db.query(Organization).filter(
            Organization.id == invitation.organization_id
        ).first()
        
        print(f"Invitación válida!\n")
        
        return {
            'invitation_id': invitation.id,
            'role': invitation.role,
            'organization_id': invitation.organization_id,
            'organization_name': organization.name if organization else 'Desconocida',
            'status': invitation.status.value,
            'expires_at': invitation.expires_at.isoformat()
        }
    
    @staticmethod
    def accept_invitation(db: Session, token: str, user_id: int) -> dict:
        """
        Acepta una invitación y vincula el usuario a la organización
        El usuario ya debe estar autenticado
        """
        # Verificar invitación
        invitation_data = InvitationService.get_invitation_by_token(db, token)
        
        if not invitation_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitación no encontrada"
            )
        
        invitation = db.query(Invitation).filter(
            Invitation.id == invitation_data['invitation_id']
        ).first()
        
        # Obtener usuario
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )
        
        # Guardar info anterior
        old_org_id = user.organization_id
        old_role = user.role

        # PRIMERO: Vincular usuario a la nueva organización
        user.organization_id = invitation.organization_id
        user.role = UserRole.USER

        # DESPUÉS: Si tenía organización anterior y era ADMIN, desactivar su org
        # original_organization_id ya fue establecido durante el registro y NO debe cambiar
        if old_org_id and old_role == UserRole.ADMIN:
            old_org = db.query(Organization).filter(Organization.id == old_org_id).first()
            if old_org:
                # Cuando un ADMIN deja su organización, se desactiva
                old_org.is_active = 0
        
        # Marcar invitación como aceptada
        invitation.status = InvitationStatus.ACCEPTED
        invitation.used_at = datetime.utcnow()
        invitation.used_by_user_id = user_id
        invitation.invitee_email = user.email
        
        db.commit()
        db.refresh(user)
        
        # Obtener información de la organización
        organization = db.query(Organization).filter(
            Organization.id == invitation.organization_id
        ).first()
        
        return {
            'message': 'Invitación aceptada exitosamente',
            'user_id': user.id,
            'role': 'USER',
            'organization': {
                'id': organization.id,
                'name': organization.name
            } if organization else None
        }
    
    @staticmethod
    def list_invitations(db: Session, organization_id: int) -> List[dict]:
        """Lista todas las invitaciones de una organización"""
        invitations = db.query(Invitation).filter(
            Invitation.organization_id == organization_id
        ).order_by(Invitation.created_at.desc()).all()
        
        result = []
        for inv in invitations:
            invited_by = db.query(User).filter(
                User.id == inv.invited_by_user_id
            ).first()
            
            result.append({
                'invitation_id': inv.id,
                'invitee_email': inv.invitee_email,
                'role': inv.role,
                'status': inv.status.value,
                'invited_by': {
                    'user_id': invited_by.id,
                    'email': invited_by.email,
                    'name': invited_by.name
                } if invited_by else None,
                'created_at': inv.created_at.isoformat(),
                'expires_at': inv.expires_at.isoformat(),
                'used_at': inv.used_at.isoformat() if inv.used_at else None
            })
        
        return result
    
    @staticmethod
    def revoke_invitation(db: Session, invitation_id: int, organization_id: int) -> bool:
        """Revoca una invitación pendiente"""
        invitation = db.query(Invitation).filter(
            and_(
                Invitation.id == invitation_id,
                Invitation.organization_id == organization_id
            )
        ).first()
        
        if not invitation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invitación no encontrada"
            )
        
        if invitation.status != InvitationStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Solo se pueden revocar invitaciones pendientes"
            )
        
        invitation.status = InvitationStatus.REVOKED
        db.commit()
        
        return True