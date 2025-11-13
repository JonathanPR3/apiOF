"""
Modelos Pydantic para gestión de permisos de acceso a cámaras
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class PermissionGrantRequest(BaseModel):
    """DTO para otorgar permiso a un usuario para ver una cámara"""
    user_id: int = Field(..., description="ID del usuario que recibirá el permiso", gt=0)
    camera_id: int = Field(..., description="ID de la cámara a la que se otorgará acceso", gt=0)

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": 5,
                "camera_id": 10
            }
        }


class PermissionGrantBatchRequest(BaseModel):
    """DTO para otorgar múltiples permisos a un usuario"""
    user_id: int = Field(..., description="ID del usuario que recibirá los permisos", gt=0)
    camera_ids: List[int] = Field(..., description="Lista de IDs de cámaras", min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": 5,
                "camera_ids": [1, 2, 3, 10]
            }
        }


class PermissionResponse(BaseModel):
    """DTO para respuesta de permiso"""
    id: int
    user_id: int
    camera_id: int
    granted_by: int
    granted_at: datetime

    # Información adicional del usuario
    user_name: Optional[str] = None
    user_email: Optional[str] = None

    # Información adicional de la cámara
    camera_alias: Optional[str] = None
    camera_location: Optional[str] = None

    # Información de quién otorgó el permiso
    granted_by_name: Optional[str] = None

    class Config:
        from_attributes = True
        orm_mode = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "user_id": 5,
                "camera_id": 10,
                "granted_by": 1,
                "granted_at": "2025-11-02T10:00:00",
                "user_name": "Juan Pérez",
                "user_email": "juan@example.com",
                "camera_alias": "Cámara Entrada Principal",
                "camera_location": "Entrada principal",
                "granted_by_name": "Admin Demo"
            }
        }


class UserWithPermissionsResponse(BaseModel):
    """DTO para usuario con lista de cámaras a las que tiene acceso"""
    user_id: int
    user_name: str
    user_email: str
    role: str
    cameras: List[dict] = Field(default_factory=list, description="Lista de cámaras permitidas")
    total_cameras: int = Field(..., description="Total de cámaras con acceso")
    message: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": 5,
                "user_name": "Juan Pérez",
                "user_email": "juan@example.com",
                "role": "USER",
                "cameras": [
                    {
                        "camera_id": 1,
                        "alias": "Cámara 1",
                        "location": "Entrada",
                        "granted_at": "2025-11-02T10:00:00"
                    }
                ],
                "total_cameras": 1,
                "message": None
            }
        }


class CameraWithPermissionsResponse(BaseModel):
    """DTO para cámara con lista de usuarios que tienen acceso"""
    camera_id: int
    camera_alias: str
    camera_location: Optional[str] = None
    users: List[dict] = Field(default_factory=list, description="Lista de usuarios con acceso")
    total_users: int = Field(..., description="Total de usuarios con acceso")
    message: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "camera_id": 1,
                "camera_alias": "Cámara Entrada Principal",
                "camera_location": "Entrada principal",
                "users": [
                    {
                        "user_id": 5,
                        "name": "Juan Pérez",
                        "email": "juan@example.com",
                        "granted_at": "2025-11-02T10:00:00",
                        "granted_by_name": "Admin Demo"
                    }
                ],
                "total_users": 1,
                "message": None
            }
        }


class PermissionStatsResponse(BaseModel):
    """DTO para estadísticas de permisos de la organización"""
    organization_id: int
    total_cameras: int
    total_users: int
    total_permissions: int
    cameras_with_restrictions: int = Field(..., description="Cámaras con permisos específicos asignados")
    users_with_access: int = Field(..., description="Usuarios con al menos un permiso")

    class Config:
        json_schema_extra = {
            "example": {
                "organization_id": 1,
                "total_cameras": 10,
                "total_users": 15,
                "total_permissions": 45,
                "cameras_with_restrictions": 8,
                "users_with_access": 12
            }
        }
