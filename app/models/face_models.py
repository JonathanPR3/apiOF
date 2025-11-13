"""
Modelos Pydantic para gestión de rostros faciales
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Literal
from datetime import datetime, date


# ===============================
# METADATA SCHEMAS
# ===============================

class FaceMetadataBase(BaseModel):
    """Schema base para metadata de rostros"""
    full_name: str = Field(..., min_length=1, max_length=200, description="Nombre completo de la persona")
    expires_at: Optional[date] = Field(None, description="Fecha de expiración del acceso")


class FaceMetadataResponse(FaceMetadataBase):
    """Response schema para metadata"""
    id: int
    face_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ===============================
# USER INFO SCHEMAS
# ===============================

class UserInfoResponse(BaseModel):
    """Información del usuario para respuestas de face"""
    id: int
    name: str
    last_name: Optional[str]
    mother_last_name: Optional[str]
    email: str
    role: str

    class Config:
        from_attributes = True


# ===============================
# FACE SCHEMAS
# ===============================

class FaceCreate(BaseModel):
    """Schema para crear un rostro"""
    user_id: Optional[int] = Field(None, description="ID del usuario (si es un rostro de usuario registrado)")
    full_name: Optional[str] = Field(None, min_length=1, max_length=200, description="Nombre completo (obligatorio si user_id es null)")
    expires_at: Optional[date] = Field(None, description="Fecha de expiración")

    @validator('full_name', always=True)
    def validate_full_name(cls, v, values):
        """Validar que full_name sea obligatorio si user_id es null"""
        if values.get('user_id') is None and not v:
            raise ValueError('full_name es obligatorio cuando user_id es null')
        return v


class FaceUpdate(BaseModel):
    """Schema para actualizar un rostro"""
    full_name: Optional[str] = Field(None, min_length=1, max_length=200)
    expires_at: Optional[date] = Field(None)


class FaceBasicResponse(BaseModel):
    """Response básico de un rostro (para creación)"""
    id: int
    organization_id: int
    user_id: Optional[int]
    type: Literal["registered_user", "non_user"]
    created_at: datetime

    class Config:
        from_attributes = True


class FaceDetailResponse(BaseModel):
    """Response detallado de un rostro con usuario"""
    id: int
    organization_id: int
    type: Literal["registered_user"]
    user: UserInfoResponse
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FaceDetailNonUserResponse(BaseModel):
    """Response detallado de un rostro sin usuario"""
    id: int
    organization_id: int
    type: Literal["non_user"]
    user_id: None = None
    metadata: FaceMetadataResponse
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FaceListItemUser(BaseModel):
    """Item de lista para rostro con usuario"""
    id: int
    type: Literal["registered_user"]
    display_name: str
    user_id: int
    email: str
    role: str
    created_at: datetime

    class Config:
        from_attributes = True


class FaceListItemNonUser(BaseModel):
    """Item de lista para rostro sin usuario"""
    id: int
    type: Literal["non_user"]
    display_name: str
    user_id: None = None
    created_at: datetime

    class Config:
        from_attributes = True


class FaceListResponse(BaseModel):
    """Response paginado para listado de rostros"""
    total: int
    page: int
    limit: int
    data: list

    class Config:
        from_attributes = True


# ===============================
# RECOGNITION SCHEMAS
# ===============================

class RecognitionRequest(BaseModel):
    """Request para reconocimiento facial"""
    threshold: float = Field(0.4, ge=0.0, le=1.0, description="Umbral de similitud (0-1)")
    top_n: int = Field(1, ge=1, le=10, description="Número de mejores matches a retornar")


class RecognitionMatchUser(BaseModel):
    """Match encontrado con usuario registrado"""
    match_found: Literal[True]
    confidence: float
    face: dict  # Contiene id, type, user

    class Config:
        from_attributes = True


class RecognitionMatchNonUser(BaseModel):
    """Match encontrado con rostro sin usuario"""
    match_found: Literal[True]
    confidence: float
    face: dict  # Contiene id, type, metadata

    class Config:
        from_attributes = True


class RecognitionNoMatch(BaseModel):
    """Sin match encontrado"""
    match_found: Literal[False]
    message: str = "No se encontró coincidencia"


# ===============================
# LINK/UNLINK SCHEMAS
# ===============================

class LinkUserRequest(BaseModel):
    """Request para vincular rostro a usuario"""
    user_id: int = Field(..., gt=0, description="ID del usuario a vincular")


class UnlinkUserRequest(BaseModel):
    """Request para desvincular rostro de usuario"""
    full_name: str = Field(..., min_length=1, max_length=200, description="Nombre completo para metadata")


# ===============================
# QUERY PARAMS SCHEMAS
# ===============================

class FaceListQueryParams(BaseModel):
    """Parámetros de query para listado"""
    type: Optional[Literal["all", "users", "non_users"]] = "all"
    search: Optional[str] = None
    page: int = Field(1, ge=1)
    limit: int = Field(20, ge=1, le=100)
