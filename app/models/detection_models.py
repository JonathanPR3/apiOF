"""
Modelos Pydantic para sistema de detección de comportamientos
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


# ===============================
# ENUMS DE DETECCIÓN
# ===============================

class BehaviorType(str, Enum):
    """Tipos de comportamientos delictivos detectables"""
    FORZADO_CERRADURA = "forzado_cerradura"
    AGRESION_PUERTA = "agresion_puerta"
    ESCALADO_VENTANA = "escalado_ventana"
    ARROJAMIENTO_OBJETOS = "arrojamiento_objetos"
    VISTA_PROLONGADA = "vista_prolongada"


class IncidentSeverity(str, Enum):
    """Severidad del incidente"""
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


class DetectionStatus(str, Enum):
    """Estado de la detección"""
    DETECTADO = "detectado"
    EN_PROCESO = "en_proceso"
    CONFIRMADO = "confirmado"
    FALSA_ALARMA = "falsa_alarma"


# ===============================
# MODELOS DE DETECCIÓN
# ===============================

class PoseKeypoint(BaseModel):
    """Punto clave detectado por YOLO Pose"""
    x: float
    y: float
    confidence: float
    label: Optional[str] = None  # ej: "nariz", "hombro_derecho", etc.


class DetectedPose(BaseModel):
    """Pose completa detectada"""
    keypoints: List[PoseKeypoint]
    bbox: List[float]  # [x1, y1, x2, y2]
    confidence: float
    person_id: Optional[int] = None


class DetectedObject(BaseModel):
    """Objeto detectado por YOLO"""
    class_name: str
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2]


class DetectionData(BaseModel):
    """Datos completos de una detección"""
    behavior_type: BehaviorType
    confidence: float = Field(..., ge=0.0, le=1.0)
    poses: List[DetectedPose] = []
    objects: List[DetectedObject] = []
    frame_number: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.now)


# ===============================
# MODELOS DE INCIDENTE EXTENDIDOS
# ===============================

class IncidentCreateExtended(BaseModel):
    """Crear un nuevo incidente con detección"""
    camera_id: int
    behavior_type: BehaviorType
    severity: IncidentSeverity = IncidentSeverity.MEDIA
    confidence: float = Field(..., ge=0.0, le=1.0)
    description: Optional[str] = None
    s3_video_url: Optional[str] = None
    s3_image_url: Optional[str] = None
    detected_poses: Optional[List[Dict]] = None  # JSON serializado
    detected_objects: Optional[List[Dict]] = None  # JSON serializado


class IncidentResponseExtended(BaseModel):
    """Respuesta de incidente con todos los datos"""
    id: int
    camera_id: int
    camera_alias: Optional[str] = None
    organization_id: int
    behavior_type: str
    severity: str
    confidence: float
    description: Optional[str]
    s3_video_url: Optional[str]
    s3_image_url: Optional[str]
    timestamp: datetime
    detected_poses: Optional[str] = None  # JSON string
    detected_objects: Optional[str] = None  # JSON string
    is_acknowledged: bool = False
    acknowledged_by: Optional[Dict] = None
    acknowledged_at: Optional[datetime] = None
    status: DetectionStatus = DetectionStatus.DETECTADO

    class Config:
        from_attributes = True


class IncidentListResponse(BaseModel):
    """DTO para lista de incidentes con metadatos"""
    incidents: List[IncidentResponseExtended]
    total: int
    organization_id: int
    message: Optional[str] = None

    class Config:
        from_attributes = True


class IncidentAcknowledge(BaseModel):
    """Reconocer/revisar un incidente"""
    status: DetectionStatus
    notes: Optional[str] = None


class IncidentFilter(BaseModel):
    """Filtros para búsqueda de incidentes"""
    camera_id: Optional[int] = None
    behavior_type: Optional[BehaviorType] = None
    severity: Optional[IncidentSeverity] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_acknowledged: Optional[bool] = None
    min_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


# ===============================
# MODELOS DE NOTIFICACIÓN
# ===============================

class NotificationPayload(BaseModel):
    """Payload para notificación push"""
    incident_id: int
    title: str
    body: str
    behavior_type: BehaviorType
    severity: IncidentSeverity
    camera_id: int
    camera_alias: Optional[str]
    confidence: float
    timestamp: datetime
    image_url: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class WebSocketMessage(BaseModel):
    """Mensaje WebSocket para notificación en tiempo real"""
    type: str  # "new_incident", "incident_update", "ping"
    data: Optional[Dict] = None
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# ===============================
# MODELOS DE SIMULACIÓN
# ===============================

class SimulationConfig(BaseModel):
    """Configuración para simulación de detecciones"""
    camera_id: int
    interval_seconds: int = Field(default=30, ge=5, le=300)
    behavior_types: List[BehaviorType] = Field(default_factory=lambda: list(BehaviorType))
    min_confidence: float = Field(default=0.6, ge=0.0, le=1.0)
    max_confidence: float = Field(default=0.95, ge=0.0, le=1.0)
    enabled: bool = True


class SimulationStatus(BaseModel):
    """Estado actual de la simulación"""
    is_running: bool
    camera_id: Optional[int] = None
    detections_generated: int = 0
    last_detection: Optional[datetime] = None
    config: Optional[SimulationConfig] = None
