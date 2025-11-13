"""
Modelos Pydantic para FastAPI
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from enum import Enum


# ===============================
# ENUMS
# ===============================

class UserRole(str, Enum):
    ADMIN = "ADMIN"
    USER = "USER"


class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


# ===============================
# MODELOS DE USUARIO
# ===============================

class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    name: str = Field(..., min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    mother_last_name: Optional[str] = Field(None, max_length=100)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    mother_last_name: Optional[str] = Field(None, max_length=100)
    role: Optional[UserRole] = None


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    last_name: Optional[str]
    mother_last_name: Optional[str]
    role: UserRole
    organization_id: int
    is_verified: bool = False
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """DTO para lista de usuarios con metadatos"""
    users: list[UserResponse]
    total: int
    organization_id: int
    message: Optional[str] = None

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


# ===============================
# MODELOS DE ORGANIZACIÓN
# ===============================

class OrganizationCreate(BaseModel):
    name: str = Field(..., max_length=255)


class OrganizationResponse(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


# ===============================
# MODELOS DE CÁMARA
# ===============================

class CameraCreate(BaseModel):
    alias: Optional[str] = Field(None, max_length=100)
    ip_address: Optional[str] = Field(None, max_length=50)
    port: Optional[int] = None
    username: Optional[str] = Field(None, max_length=100)


class CameraResponse(BaseModel):
    id: int
    alias: Optional[str]
    ip_address: Optional[str]
    port: Optional[int]
    username: Optional[str]
    organization_id: int

    class Config:
        from_attributes = True


# ===============================
# MODELOS DE FACE
# ===============================

class FaceCreate(BaseModel):
    user_id: Optional[int] = None
    s3_image_url: Optional[str] = Field(None, max_length=500)
    embedding: Optional[str] = None


class FaceResponse(BaseModel):
    id: int
    organization_id: int
    user_id: Optional[int]
    s3_image_url: Optional[str]
    embedding: Optional[str]

    class Config:
        from_attributes = True


# ===============================
# MODELOS DE INCIDENTE
# ===============================

class IncidentCreate(BaseModel):
    camera_id: int
    s3_video_url: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    confidence: Optional[float] = None


class IncidentResponse(BaseModel):
    id: int
    camera_id: int
    organization_id: int
    s3_video_url: Optional[str]
    description: Optional[str]
    timestamp: datetime
    confidence: Optional[float]

    class Config:
        from_attributes = True


# ===============================
# MODELOS DE INVITACIONES
# ===============================

class InvitationStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"
    REVOKED = "revoked"


class InvitationCreate(BaseModel):
    expires_in_minutes: int = Field(default=10, ge=5, le=1440)
    # NO tiene invitee_email - invitación universal
    # NO tiene role - siempre USER


class InvitationResponse(BaseModel):
    invitation_id: int
    role: str
    organization_id: int
    organization_name: Optional[str]
    token: Optional[str] = None
    invitation_link: Optional[str] = None
    status: str
    created_at: str
    expires_at: str
    used_at: Optional[str] = None

    class Config:
        from_attributes = True


class InvitationAcceptRequest(BaseModel):
    token: str


class InvitationListResponse(BaseModel):
    """DTO para lista de invitaciones con metadatos"""
    invitations: list[dict]
    total: int
    organization_id: int
    message: Optional[str] = None

    class Config:
        from_attributes = True


# ===============================
# MODELOS DE JOIN REQUESTS
# ===============================

class JoinRequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


# REEMPLAZAR JoinRequestCreate existente con:

class JoinRequestCreate(BaseModel):
    invitation_token: str  # Token de la invitación
    message: Optional[str] = Field(None, max_length=500)

class JoinRequestReview(BaseModel):
    approved: bool
    admin_notes: Optional[str] = Field(None, max_length=500)
    assigned_role: Optional[str] = Field(default="USER")


class JoinRequestResponse(BaseModel):
    id: int
    user_id: int
    user_email: str
    user_name: str
    organization_id: int
    organization_name: str
    status: str
    message: Optional[str]
    admin_notes: Optional[str]
    created_at: str
    reviewed_at: Optional[str]
    reviewed_by: Optional[dict]

    class Config:
        from_attributes = True


class JoinRequestListResponse(BaseModel):
    """DTO para lista de solicitudes de unión con metadatos"""
    requests: list[dict]
    total: int
    message: Optional[str] = None

    class Config:
        from_attributes = True


# ===============================
# MODELOS DE VERIFICACIÓN DE EMAIL
# ===============================

class EmailVerificationRequest(BaseModel):
    """Request para verificar código de email"""
    email: EmailStr
    verification_code: str = Field(..., min_length=6, max_length=6)


class ResendVerificationRequest(BaseModel):
    """Request para reenviar código de verificación"""
    email: EmailStr


# ===============================
# MODELOS DE RECUPERACIÓN DE CONTRASEÑA
# ===============================

class ForgotPasswordRequest(BaseModel):
    """Request para solicitar código de recuperación de contraseña"""
    email: EmailStr


class VerifyResetCodeRequest(BaseModel):
    """Request para verificar código de recuperación"""
    email: EmailStr
    reset_code: str = Field(..., min_length=6, max_length=6)


class ResetPasswordRequest(BaseModel):
    """Request para restablecer contraseña con código"""
    email: EmailStr
    reset_code: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=8)