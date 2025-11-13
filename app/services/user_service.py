"""
Servicios con MySQL y SQLAlchemy
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List
from datetime import datetime, timedelta
import uuid
import random
import string

from app.database import User, Organization, Camera, Face, Incident, UserRole
from app.models.base_models import (
    UserRegisterRequest, UserLoginRequest, UserUpdateRequest,
    UserResponse, AuthResponse, CameraCreate, FaceCreate, IncidentCreate
)
from app.services.auth_service import AuthService, ACCESS_TOKEN_EXPIRE_MINUTES
from app.services.email_service import email_service, EmailServiceException
from fastapi import HTTPException, status


class UserService:
    """Servicio para gestión de usuarios"""
    
    @staticmethod
    def create_user(db: Session, user_data: UserRegisterRequest, commit: bool = True) -> User:
        """
        Crea un nuevo usuario en la base de datos y su organización

        Args:
            db: Sesión de base de datos
            user_data: Datos del usuario a crear
            commit: Si True, hace commit automáticamente. Si False, solo hace flush.

        Returns:
            User: Usuario creado
        """

        # Verificar si el email ya existe
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email ya está registrado"
            )

        # Crear organización automáticamente para el nuevo usuario
        # Nombre de organización basado en el nombre del usuario
        org_name = f"{user_data.name}"
        if user_data.last_name:
            org_name += f" {user_data.last_name}"

        new_org = Organization(name=org_name)
        db.add(new_org)
        db.flush()  # Para obtener el ID de la organización

        # Hashear contraseña
        hashed_password = AuthService.hash_password(user_data.password)

        # Crear cognito_sub único
        cognito_sub = f"user_{uuid.uuid4()}"

        # Crear usuario como ADMIN de su propia organización
        new_user = User(
            cognito_sub=cognito_sub,
            name=user_data.name,
            last_name=user_data.last_name,
            mother_last_name=user_data.mother_last_name,
            email=user_data.email,
            password_hash=hashed_password,
            role=UserRole.ADMIN,  # Siempre ADMIN al registrarse
            organization_id=new_org.id,
            original_organization_id=new_org.id  # Guardar referencia a su org original
        )

        db.add(new_user)

        if commit:
            db.commit()
            db.refresh(new_user)
        else:
            db.flush()  # Solo para obtener el ID sin hacer commit

        return new_user
    
    @staticmethod
    def authenticate_user(db: Session, login_data: UserLoginRequest) -> tuple[User, str]:
        """
        Autentica un usuario y retorna el usuario y token JWT
        
        Returns:
            tuple: (User, access_token)
        """
        # Buscar usuario por email
        user = db.query(User).filter(User.email == login_data.email).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email o contraseña incorrectos"
            )
        
        # Verificar contraseña
        if not AuthService.verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email o contraseña incorrectos"
            )
        
        # Crear token JWT
        token_data = {
            "user_id": user.id,
            "email": user.email,
            "role": user.role.value,
            "organization_id": user.organization_id
        }
        
        access_token = AuthService.create_access_token(token_data)
        
        return user, access_token
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
        """Obtiene un usuario por ID"""
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        """Obtiene un usuario por email"""
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def update_user(db: Session, user_id: int, update_data: UserUpdateRequest) -> Optional[User]:
        """Actualiza un usuario"""
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            return None
        
        # Actualizar solo los campos proporcionados
        if update_data.name is not None:
            user.name = update_data.name
        if update_data.last_name is not None:
            user.last_name = update_data.last_name
        if update_data.mother_last_name is not None:
            user.mother_last_name = update_data.mother_last_name
        if update_data.role is not None:
            user.role = update_data.role
        
        db.commit()
        db.refresh(user)
        
        return user
    
    @staticmethod
    def delete_user(db: Session, user_id: int) -> bool:
        """Elimina un usuario (hard delete)"""
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            return False
        
        db.delete(user)
        db.commit()
        
        return True
    
    @staticmethod
    def get_users_by_organization(db: Session, organization_id: int) -> List[User]:
        """Obtiene todos los usuarios de una organización"""
        return db.query(User).filter(User.organization_id == organization_id).all()
    
    @staticmethod
    def change_password(db: Session, user_id: int, new_password: str) -> bool:
        """Cambia la contraseña de un usuario"""
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            return False

        user.password_hash = AuthService.hash_password(new_password)
        db.commit()

        return True

    @staticmethod
    def generate_verification_code() -> str:
        """Genera un código de verificación de 6 dígitos"""
        return ''.join(random.choices(string.digits, k=6))

    @staticmethod
    def send_verification_code(db: Session, user_id: int, commit: bool = True) -> bool:
        """
        Genera y envía un código de verificación al usuario

        Args:
            db: Sesión de base de datos
            user_id: ID del usuario
            commit: Si True, hace commit después de actualizar el código

        Returns:
            bool: True si se envió correctamente

        Raises:
            EmailServiceException: Si hay un error al enviar el correo
        """
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Generar código de 6 dígitos
        verification_code = UserService.generate_verification_code()

        # Código expira en 10 minutos
        expires_at = datetime.utcnow() + timedelta(minutes=10)

        # Actualizar usuario con el código
        user.verification_code = verification_code
        user.verification_code_expires_at = expires_at

        if commit:
            db.commit()
        else:
            db.flush()

        # Enviar correo (esto puede lanzar EmailServiceException)
        success = email_service.send_verification_code(
            to_email=user.email,
            verification_code=verification_code,
            user_name=user.name
        )

        return success

    @staticmethod
    def verify_email_code(db: Session, email: str, verification_code: str) -> bool:
        """
        Verifica el código de verificación del usuario

        Returns:
            bool: True si el código es válido y el email fue verificado

        Raises:
            HTTPException: Si el código es inválido, expiró o el usuario ya está verificado
        """
        user = db.query(User).filter(User.email == email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Verificar si el usuario ya está verificado
        if user.is_verified == 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está verificado"
            )

        # Verificar si hay un código de verificación
        if not user.verification_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No hay código de verificación pendiente. Solicita uno nuevo"
            )

        # Verificar si el código ha expirado
        if user.verification_code_expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El código de verificación ha expirado. Solicita uno nuevo"
            )

        # Verificar si el código es correcto
        if user.verification_code != verification_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Código de verificación incorrecto"
            )

        # Marcar el email como verificado y limpiar el código
        user.is_verified = 1
        user.verification_code = None
        user.verification_code_expires_at = None
        db.commit()

        return True

    @staticmethod
    def resend_verification_code(db: Session, email: str) -> bool:
        """
        Reenvía un código de verificación a un usuario

        Returns:
            bool: True si se envió correctamente

        Raises:
            HTTPException: Si el usuario no existe o ya está verificado
        """
        user = db.query(User).filter(User.email == email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Verificar si el usuario ya está verificado
        if user.is_verified == 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El email ya está verificado"
            )

        # Generar y enviar nuevo código
        return UserService.send_verification_code(db, user.id)

    # ===============================
    # MÉTODOS DE RECUPERACIÓN DE CONTRASEÑA
    # ===============================

    @staticmethod
    def send_password_reset_code(db: Session, email: str, commit: bool = True) -> bool:
        """
        Genera y envía un código de recuperación de contraseña al usuario

        Args:
            db: Sesión de base de datos
            email: Email del usuario
            commit: Si True, hace commit después de actualizar el código

        Returns:
            bool: True si se envió correctamente

        Raises:
            HTTPException: Si el usuario no existe
            EmailServiceException: Si hay un error al enviar el correo
        """
        user = db.query(User).filter(User.email == email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Generar código de 6 dígitos (reutilizamos el mismo campo)
        reset_code = UserService.generate_verification_code()

        # Código expira en 10 minutos
        expires_at = datetime.utcnow() + timedelta(minutes=10)

        # Actualizar usuario con el código de recuperación
        user.verification_code = reset_code
        user.verification_code_expires_at = expires_at

        if commit:
            db.commit()
        else:
            db.flush()

        # Enviar correo (esto puede lanzar EmailServiceException)
        success = email_service.send_password_reset_code(
            to_email=user.email,
            reset_code=reset_code,
            user_name=user.name
        )

        return success

    @staticmethod
    def verify_reset_code(db: Session, email: str, reset_code: str) -> bool:
        """
        Verifica el código de recuperación de contraseña

        Args:
            db: Sesión de base de datos
            email: Email del usuario
            reset_code: Código de 6 dígitos

        Returns:
            bool: True si el código es válido

        Raises:
            HTTPException: Si el código es inválido o ha expirado
        """
        user = db.query(User).filter(User.email == email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado"
            )

        # Verificar si hay un código de recuperación
        if not user.verification_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No hay código de recuperación pendiente. Solicita uno nuevo"
            )

        # Verificar si el código ha expirado
        if user.verification_code_expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El código de recuperación ha expirado. Solicita uno nuevo"
            )

        # Verificar si el código es correcto
        if user.verification_code != reset_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Código de recuperación incorrecto"
            )

        return True

    @staticmethod
    def reset_password_with_code(db: Session, email: str, reset_code: str, new_password: str) -> bool:
        """
        Restablece la contraseña del usuario usando un código de recuperación

        Args:
            db: Sesión de base de datos
            email: Email del usuario
            reset_code: Código de 6 dígitos
            new_password: Nueva contraseña

        Returns:
            bool: True si la contraseña fue restablecida exitosamente

        Raises:
            HTTPException: Si el código es inválido o ha expirado
        """
        # Primero verificar que el código es válido
        UserService.verify_reset_code(db, email, reset_code)

        # Si llegamos aquí, el código es válido, cambiar la contraseña
        user = db.query(User).filter(User.email == email).first()

        # Hashear nueva contraseña
        user.password_hash = AuthService.hash_password(new_password)

        # Limpiar el código de recuperación
        user.verification_code = None
        user.verification_code_expires_at = None

        db.commit()

        return True


class OrganizationService:
    """Servicio para gestión de organizaciones"""
    
    @staticmethod
    def create_organization(db: Session, name: str) -> Organization:
        """Crea una nueva organización"""
        new_org = Organization(name=name)
        db.add(new_org)
        db.commit()
        db.refresh(new_org)
        return new_org
    
    @staticmethod
    def get_organization(db: Session, org_id: int) -> Optional[Organization]:
        """Obtiene una organización por ID"""
        return db.query(Organization).filter(Organization.id == org_id).first()
    
    @staticmethod
    def list_organizations(db: Session) -> List[Organization]:
        """Lista todas las organizaciones"""
        return db.query(Organization).all()


class CameraService:
    """Servicio para gestión de cámaras"""
    
    @staticmethod
    def create_camera(db: Session, camera_data: CameraCreate, organization_id: int) -> Camera:
        """Crea una nueva cámara"""
        new_camera = Camera(
            alias=camera_data.alias,
            ip_address=camera_data.ip_address,
            port=camera_data.port,
            username=camera_data.username,
            organization_id=organization_id
        )
        
        db.add(new_camera)
        db.commit()
        db.refresh(new_camera)
        
        return new_camera
    
    @staticmethod
    def get_camera(db: Session, camera_id: int) -> Optional[Camera]:
        """Obtiene una cámara por ID"""
        return db.query(Camera).filter(Camera.id == camera_id).first()
    
    @staticmethod
    def list_cameras_by_organization(db: Session, organization_id: int) -> List[Camera]:
        """Lista todas las cámaras de una organización"""
        return db.query(Camera).filter(Camera.organization_id == organization_id).all()
    
    @staticmethod
    def delete_camera(db: Session, camera_id: int) -> bool:
        """Elimina una cámara"""
        camera = db.query(Camera).filter(Camera.id == camera_id).first()
        
        if not camera:
            return False
        
        db.delete(camera)
        db.commit()
        
        return True


class FaceService:
    """Servicio para gestión de rostros"""
    
    @staticmethod
    def create_face(db: Session, face_data: FaceCreate, organization_id: int) -> Face:
        """Crea un nuevo registro de rostro"""
        new_face = Face(
            organization_id=organization_id,
            user_id=face_data.user_id,
            s3_image_url=face_data.s3_image_url,
            embedding=face_data.embedding
        )
        
        db.add(new_face)
        db.commit()
        db.refresh(new_face)
        
        return new_face
    
    @staticmethod
    def get_face(db: Session, face_id: int) -> Optional[Face]:
        """Obtiene un rostro por ID"""
        return db.query(Face).filter(Face.id == face_id).first()
    
    @staticmethod
    def list_faces_by_organization(db: Session, organization_id: int) -> List[Face]:
        """Lista todos los rostros de una organización"""
        return db.query(Face).filter(Face.organization_id == organization_id).all()
    
    @staticmethod
    def list_faces_by_user(db: Session, user_id: int) -> List[Face]:
        """Lista todos los rostros de un usuario"""
        return db.query(Face).filter(Face.user_id == user_id).all()


class IncidentService:
    """Servicio para gestión de incidentes"""
    
    @staticmethod
    def create_incident(db: Session, incident_data: IncidentCreate, organization_id: int) -> Incident:
        """Crea un nuevo incidente"""
        new_incident = Incident(
            camera_id=incident_data.camera_id,
            organization_id=organization_id,
            s3_video_url=incident_data.s3_video_url,
            description=incident_data.description,
            confidence=incident_data.confidence
        )
        
        db.add(new_incident)
        db.commit()
        db.refresh(new_incident)
        
        return new_incident
    
    @staticmethod
    def get_incident(db: Session, incident_id: int) -> Optional[Incident]:
        """Obtiene un incidente por ID"""
        return db.query(Incident).filter(Incident.id == incident_id).first()
    
    @staticmethod
    def list_incidents_by_organization(db: Session, organization_id: int) -> List[Incident]:
        """Lista todos los incidentes de una organización"""
        return db.query(Incident).filter(Incident.organization_id == organization_id).all()
    
    @staticmethod
    def list_incidents_by_camera(db: Session, camera_id: int) -> List[Incident]:
        """Lista todos los incidentes de una cámara"""
        return db.query(Incident).filter(Incident.camera_id == camera_id).all()