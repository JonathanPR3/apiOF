"""
Modelos Pydantic para gestión de cámaras RTSP
"""

from pydantic import BaseModel, Field, validator, IPvAnyAddress
from typing import Optional
from datetime import datetime
import ipaddress


class CameraCreate(BaseModel):
    """DTO para crear una cámara"""
    alias: str = Field(..., min_length=1, max_length=100, description="Alias único de la cámara")
    ip_address: str = Field(..., description="Dirección IP de la cámara (IPv4 o IPv6)")
    port: int = Field(..., ge=1, le=65535, description="Puerto RTSP (1-65535)")
    rtsp_url: Optional[str] = Field(None, max_length=500, description="URL RTSP completa (opcional)")
    username: Optional[str] = Field(None, max_length=100, description="Usuario RTSP")
    password: Optional[str] = Field(None, max_length=100, description="Contraseña RTSP")
    location: Optional[str] = Field(None, max_length=200, description="Ubicación física de la cámara")
    description: Optional[str] = Field(None, max_length=500, description="Descripción adicional")

    @validator('alias')
    def validate_alias(cls, v):
        """Validar que el alias no esté vacío y no tenga caracteres extraños"""
        v = v.strip()
        if not v:
            raise ValueError("El alias no puede estar vacío")
        if len(v) < 1:
            raise ValueError("El alias debe tener al menos 1 caracter")
        return v

    @validator('ip_address')
    def validate_ip(cls, v):
        """Validar que sea una dirección IP válida (IPv4 o IPv6)"""
        try:
            # Intenta parsear como IP
            ipaddress.ip_address(v)
            return v
        except ValueError:
            raise ValueError(f"'{v}' no es una dirección IP válida (IPv4 o IPv6)")

    @validator('port')
    def validate_port(cls, v):
        """Validar que el puerto esté en el rango válido"""
        if not isinstance(v, int):
            raise ValueError("El puerto debe ser un número entero")
        if v < 1 or v > 65535:
            raise ValueError("El puerto debe estar entre 1 y 65535")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "alias": "Cámara Entrada Principal",
                "ip_address": "192.168.1.100",
                "port": 554,
                "rtsp_url": "rtsp://192.168.1.100:554/stream1",
                "username": "admin",
                "password": "password123",
                "location": "Entrada principal del edificio",
                "description": "Cámara HD con visión nocturna"
            }
        }


class CameraUpdate(BaseModel):
    """DTO para actualizar una cámara"""
    alias: Optional[str] = Field(None, min_length=1, max_length=100, description="Nuevo alias")
    ip_address: Optional[str] = Field(None, description="Nueva dirección IP")
    port: Optional[int] = Field(None, ge=1, le=65535, description="Nuevo puerto")
    rtsp_url: Optional[str] = Field(None, max_length=500, description="Nueva URL RTSP")
    username: Optional[str] = Field(None, max_length=100, description="Nuevo usuario")
    password: Optional[str] = Field(None, max_length=100, description="Nueva contraseña")
    location: Optional[str] = Field(None, max_length=200, description="Nueva ubicación")
    description: Optional[str] = Field(None, max_length=500, description="Nueva descripción")

    @validator('alias')
    def validate_alias(cls, v):
        """Validar alias si se proporciona"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("El alias no puede estar vacío")
        return v

    @validator('ip_address')
    def validate_ip(cls, v):
        """Validar IP si se proporciona"""
        if v is not None:
            try:
                ipaddress.ip_address(v)
                return v
            except ValueError:
                raise ValueError(f"'{v}' no es una dirección IP válida")
        return v

    @validator('port')
    def validate_port(cls, v):
        """Validar puerto si se proporciona"""
        if v is not None:
            if not isinstance(v, int):
                raise ValueError("El puerto debe ser un número entero")
            if v < 1 or v > 65535:
                raise ValueError("El puerto debe estar entre 1 y 65535")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "alias": "Cámara Entrada Actualizada",
                "location": "Nueva ubicación"
            }
        }


class CameraResponse(BaseModel):
    """DTO para respuesta de cámara"""
    id: int
    alias: str
    ip_address: str
    port: int
    rtsp_url: Optional[str] = None
    username: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    organization_id: int
    created_at: datetime

    class Config:
        from_attributes = True  # Pydantic v2
        orm_mode = True  # Pydantic v1 compatibility
        json_schema_extra = {
            "example": {
                "id": 1,
                "alias": "Cámara Entrada Principal",
                "ip_address": "192.168.1.100",
                "port": 554,
                "rtsp_url": "rtsp://192.168.1.100:554/stream1",
                "username": "admin",
                "location": "Entrada principal",
                "description": "Cámara HD",
                "organization_id": 1,
                "created_at": "2025-11-02T10:00:00"
            }
        }


class CameraListResponse(BaseModel):
    """DTO para lista de cámaras con metadatos"""
    cameras: list[CameraResponse]
    total: int
    organization_id: int
    message: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "cameras": [
                    {
                        "id": 1,
                        "alias": "Cámara 1",
                        "ip_address": "192.168.1.100",
                        "port": 554,
                        "rtsp_url": "rtsp://192.168.1.100:554/stream1",
                        "username": "admin",
                        "location": "Entrada",
                        "description": "Principal",
                        "organization_id": 1,
                        "created_at": "2025-11-02T10:00:00"
                    }
                ],
                "total": 1,
                "organization_id": 1,
                "message": None
            }
        }
