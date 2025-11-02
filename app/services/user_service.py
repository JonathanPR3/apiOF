"""
Servicios con MySQL y SQLAlchemy
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, List
from datetime import datetime, timedelta
import uuid

from app.database import User, Organization, Camera, Face, Incident, UserRole
from app.models.base_models import (
    UserRegisterRequest, UserLoginRequest, UserUpdateRequest,
    UserResponse, AuthResponse, CameraCreate, FaceCreate, IncidentCreate
)
from app.services.auth_service import AuthService, ACCESS_TOKEN_EXPIRE_MINUTES
from fastapi import HTTPException, status


class UserService:
    """Servicio para gestión de usuarios"""
    
    @staticmethod
    def create_user(db: Session, user_data: UserRegisterRequest) -> User:
        """Crea un nuevo usuario en la base de datos y su organización"""
        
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
        db.commit()
        db.refresh(new_user)
        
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