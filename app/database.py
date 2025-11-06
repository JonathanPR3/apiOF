"""
Configuración de base de datos MySQL con SQLAlchemy
"""

from sqlalchemy import create_engine, Column, BigInteger, String, Integer, Float, Text, DateTime, Enum as SQLEnum, ForeignKey, TIMESTAMP
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func
from datetime import datetime
import os
import enum
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# Variables de entorno para la conexión
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '3306')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'vigilancia_db')

# Validar que la contraseña esté configurada
if not DB_PASSWORD:
    print("ADVERTENCIA: DB_PASSWORD no esta configurado en .env")
    print("Crea un archivo .env con tu contrasena de MySQL")

# URL de conexión
DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

print(f"Conectando a MySQL: {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

# Crear engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Verificar conexión antes de usar
    pool_recycle=3600,   # Reciclar conexiones cada hora
    echo=False           # Cambiar a True para debug SQL
)

# Crear sesión
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base para modelos
Base = declarative_base()

# Enums
class UserRole(enum.Enum):
    ADMIN = "ADMIN"
    USER = "USER"


class InvitationStatus(enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    REVOKED = "revoked"


class JoinRequestStatus(enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"




# ===============================
# MODELOS DE BASE DE DATOS
# ===============================

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, default='')
    is_active = Column(Integer, nullable=False, default=1)  # 1 = activa, 0 = desactivada

    # Relaciones
    users = relationship("User", back_populates="organization", foreign_keys="[User.organization_id]", cascade="all, delete-orphan")
    original_users = relationship("User", foreign_keys="[User.original_organization_id]")  # Usuarios que originalmente pertenecían a esta org
    cameras = relationship("Camera", back_populates="organization", cascade="all, delete-orphan")
    faces = relationship("Face", back_populates="organization", cascade="all, delete-orphan")
    incidents = relationship("Incident", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    cognito_sub = Column(String(255), nullable=False, unique=True)
    name = Column(String(100), nullable=False)
    last_name = Column(String(100))
    mother_last_name = Column(String(100))
    email = Column(String(150), nullable=False, unique=True)
    password_hash = Column(String(255))
    role = Column(SQLEnum(UserRole), default=UserRole.USER)
    organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=True)
    original_organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='SET NULL'), nullable=True)  # Org original cuando era ADMIN

    # Campos para verificación de email
    is_verified = Column(Integer, nullable=False, default=0)  # 0 = no verificado, 1 = verificado
    verification_code = Column(String(10), nullable=True)
    verification_code_expires_at = Column(TIMESTAMP, nullable=True)

    # Relaciones
    organization = relationship("Organization", back_populates="users", foreign_keys=[organization_id])
    faces = relationship("Face", back_populates="user")
    camera_permissions = relationship("UserCameraPermission", back_populates="user", foreign_keys="UserCameraPermission.user_id", cascade="all, delete-orphan")


class Camera(Base):
    __tablename__ = "cameras"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    alias = Column(String(100), nullable=False)
    ip_address = Column(String(50), nullable=False)
    port = Column(Integer, nullable=False)
    rtsp_url = Column(String(500), nullable=True)
    username = Column(String(100), nullable=True)
    password = Column(String(100), nullable=True)
    location = Column(String(200), nullable=True)
    description = Column(String(500), nullable=True)
    organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())

    # Relaciones
    organization = relationship("Organization", back_populates="cameras")
    incidents = relationship("Incident", back_populates="camera")
    permissions = relationship("UserCameraPermission", back_populates="camera", cascade="all, delete-orphan")


class UserCameraPermission(Base):
    __tablename__ = "user_camera_permissions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    camera_id = Column(BigInteger, ForeignKey('cameras.id', ondelete='CASCADE'), nullable=False)
    granted_by = Column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    granted_at = Column(TIMESTAMP, server_default=func.current_timestamp())

    # Relaciones
    user = relationship("User", back_populates="camera_permissions", foreign_keys=[user_id])
    camera = relationship("Camera", back_populates="permissions")
    granted_by_user = relationship("User", foreign_keys=[granted_by])


class Face(Base):
    __tablename__ = "faces"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    user_id = Column(BigInteger, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    embedding = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    # Relaciones
    organization = relationship("Organization", back_populates="faces")
    user = relationship("User", back_populates="faces")
    face_metadata = relationship("FaceMetadata", back_populates="face", uselist=False, cascade="all, delete-orphan")


class FaceMetadata(Base):
    __tablename__ = "face_metadata"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    face_id = Column(BigInteger, ForeignKey('faces.id', ondelete='CASCADE'), nullable=False, unique=True)
    full_name = Column(String(200), nullable=False)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())

    # Relaciones
    face = relationship("Face", back_populates="face_metadata")


class Incident(Base):
    __tablename__ = "incidents"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    camera_id = Column(BigInteger, ForeignKey('cameras.id', ondelete='CASCADE'), nullable=False)
    organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    s3_video_url = Column(String(500))
    description = Column(Text)
    timestamp = Column(TIMESTAMP, server_default=func.current_timestamp())
    confidence = Column(Float)
    
    # Relaciones
    camera = relationship("Camera", back_populates="incidents")
    organization = relationship("Organization", back_populates="incidents")


class Invitation(Base):
    __tablename__ = "invitations"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    invitee_email = Column(String(150), nullable=True)  # NULL hasta que se acepta
    role = Column(String(50), nullable=False, default='USER')
    organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    invited_by_user_id = Column(BigInteger, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    status = Column(SQLEnum(InvitationStatus), default=InvitationStatus.PENDING, nullable=False)
    token_hash = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    expires_at = Column(TIMESTAMP, nullable=False)
    used_at = Column(TIMESTAMP, nullable=True)
    used_by_user_id = Column(BigInteger, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    
    # Relaciones
    organization = relationship("Organization", foreign_keys=[organization_id])
    invited_by = relationship("User", foreign_keys=[invited_by_user_id])
    used_by = relationship("User", foreign_keys=[used_by_user_id])


class JoinRequest(Base):
    __tablename__ = "join_requests"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    organization_id = Column(BigInteger, ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    invitation_token = Column(String(500), nullable=True)  # Token usado para crear la solicitud
    status = Column(SQLEnum(JoinRequestStatus), default=JoinRequestStatus.PENDING, nullable=False)
    message = Column(Text, nullable=True)
    admin_notes = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    reviewed_at = Column(TIMESTAMP, nullable=True)
    reviewed_by_user_id = Column(BigInteger, ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    
    # Relaciones
    user = relationship("User", foreign_keys=[user_id])
    organization = relationship("Organization", foreign_keys=[organization_id])
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_user_id])


# ===============================
# FUNCIONES DE UTILIDAD
# ===============================

def get_db():
    """
    Dependency para obtener sesión de base de datos
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """
    Crear todas las tablas en la base de datos
    """
    Base.metadata.create_all(bind=engine)
    print("Tablas creadas exitosamente")


def drop_tables():
    """
    Eliminar todas las tablas (usar con cuidado)
    """
    Base.metadata.drop_all(bind=engine)
    print("Tablas eliminadas")