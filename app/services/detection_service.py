"""
Servicio de detección simulada de comportamientos delictivos
"""

import random
import asyncio
import json
from datetime import datetime
from typing import Optional, List, Dict
from sqlalchemy.orm import Session

from app.models.detection_models import (
    BehaviorType,
    IncidentSeverity,
    DetectionData,
    PoseKeypoint,
    DetectedPose,
    DetectedObject,
    SimulationConfig
)
from app.database import Incident, Camera


class DetectionSimulator:
    """
    Simulador de detecciones de comportamientos delictivos
    Genera detecciones aleatorias para pruebas
    """

    def __init__(self):
        self.is_running = False
        self.detection_count = 0
        self.task: Optional[asyncio.Task] = None

        # Configuración por defecto
        self.config: Optional[SimulationConfig] = None

        # Descripciones para cada tipo de comportamiento
        self.behavior_descriptions = {
            BehaviorType.FORZADO_CERRADURA: [
                "Persona manipulando cerradura con herramientas",
                "Intento de forzar entrada con ganzúa detectado",
                "Actividad sospechosa en cerradura de puerta principal"
            ],
            BehaviorType.AGRESION_PUERTA: [
                "Golpes violentos detectados en puerta",
                "Intento de derribar puerta detectado",
                "Persona pateando puerta repetidamente"
            ],
            BehaviorType.ESCALADO_VENTANA: [
                "Persona escalando hacia ventana detectada",
                "Intento de ingreso por ventana en curso",
                "Actividad de escalamiento en fachada detectada"
            ],
            BehaviorType.ARROJAMIENTO_OBJETOS: [
                "Lanzamiento de objetos contra propiedad detectado",
                "Persona arrojando piedras u objetos detectada",
                "Acto vandálico: arrojamiento de objetos"
            ],
            BehaviorType.VISTA_PROLONGADA: [
                "Persona vigilando entrada por tiempo prolongado",
                "Comportamiento de vigilancia sospechoso detectado",
                "Individuo observando propiedad repetidamente"
            ]
        }

    def generate_random_pose(self) -> DetectedPose:
        """Genera una pose simulada con keypoints"""
        keypoints = []
        keypoint_labels = [
            "nariz", "ojo_izq", "ojo_der", "oreja_izq", "oreja_der",
            "hombro_izq", "hombro_der", "codo_izq", "codo_der",
            "muneca_izq", "muneca_der", "cadera_izq", "cadera_der",
            "rodilla_izq", "rodilla_der", "tobillo_izq", "tobillo_der"
        ]

        # Generar keypoints aleatorios
        for label in keypoint_labels:
            keypoints.append(PoseKeypoint(
                x=random.uniform(0, 1920),  # Asumiendo resolución 1920x1080
                y=random.uniform(0, 1080),
                confidence=random.uniform(0.5, 0.99),
                label=label
            ))

        return DetectedPose(
            keypoints=keypoints,
            bbox=[
                random.uniform(0, 1000),  # x1
                random.uniform(0, 500),   # y1
                random.uniform(1000, 1920), # x2
                random.uniform(500, 1080)   # y2
            ],
            confidence=random.uniform(0.7, 0.99),
            person_id=random.randint(1, 100)
        )

    def generate_random_objects(self, behavior_type: BehaviorType) -> List[DetectedObject]:
        """Genera objetos detectados según el tipo de comportamiento"""
        objects = []

        # Objetos relevantes según el comportamiento
        behavior_objects = {
            BehaviorType.FORZADO_CERRADURA: ["herramienta", "mano", "ganzua"],
            BehaviorType.AGRESION_PUERTA: ["persona", "pie", "objeto_contundente"],
            BehaviorType.ESCALADO_VENTANA: ["persona", "escalera", "ventana"],
            BehaviorType.ARROJAMIENTO_OBJETOS: ["piedra", "botella", "persona"],
            BehaviorType.VISTA_PROLONGADA: ["persona", "telefono", "binoculares"]
        }

        possible_objects = behavior_objects.get(behavior_type, ["persona", "objeto"])
        num_objects = random.randint(1, 3)

        for _ in range(num_objects):
            objects.append(DetectedObject(
                class_name=random.choice(possible_objects),
                confidence=random.uniform(0.6, 0.98),
                bbox=[
                    random.uniform(0, 1000),
                    random.uniform(0, 500),
                    random.uniform(1000, 1920),
                    random.uniform(500, 1080)
                ]
            ))

        return objects

    def determine_severity(self, behavior_type: BehaviorType, confidence: float) -> IncidentSeverity:
        """Determina la severidad según el tipo y confianza"""
        # Severidades base por comportamiento
        base_severity = {
            BehaviorType.FORZADO_CERRADURA: IncidentSeverity.ALTA,
            BehaviorType.AGRESION_PUERTA: IncidentSeverity.ALTA,
            BehaviorType.ESCALADO_VENTANA: IncidentSeverity.CRITICA,
            BehaviorType.ARROJAMIENTO_OBJETOS: IncidentSeverity.MEDIA,
            BehaviorType.VISTA_PROLONGADA: IncidentSeverity.MEDIA
        }

        severity = base_severity.get(behavior_type, IncidentSeverity.MEDIA)

        # Aumentar severidad si la confianza es muy alta
        if confidence > 0.9:
            if severity == IncidentSeverity.MEDIA:
                severity = IncidentSeverity.ALTA
            elif severity == IncidentSeverity.ALTA:
                severity = IncidentSeverity.CRITICA

        return severity

    def generate_detection(self, behavior_type: Optional[BehaviorType] = None) -> DetectionData:
        """Genera una detección simulada"""
        if behavior_type is None:
            behavior_type = random.choice(list(BehaviorType))

        # Generar confianza aleatoria
        confidence = random.uniform(
            self.config.min_confidence if self.config else 0.6,
            self.config.max_confidence if self.config else 0.95
        )

        # Generar pose y objetos
        poses = [self.generate_random_pose()]
        objects = self.generate_random_objects(behavior_type)

        return DetectionData(
            behavior_type=behavior_type,
            confidence=confidence,
            poses=poses,
            objects=objects,
            frame_number=random.randint(1, 10000),
            timestamp=datetime.now()
        )

    def create_incident_from_detection(
        self,
        db: Session,
        camera_id: int,
        organization_id: int,
        detection: DetectionData
    ) -> Incident:
        """Crea un incidente en la BD a partir de una detección"""

        # Determinar severidad
        severity = self.determine_severity(detection.behavior_type, detection.confidence)

        # Seleccionar descripción aleatoria
        descriptions = self.behavior_descriptions.get(detection.behavior_type, ["Comportamiento detectado"])
        description = random.choice(descriptions)

        # Serializar datos de detección
        poses_json = json.dumps([
            {
                "keypoints": [
                    {"x": kp.x, "y": kp.y, "confidence": kp.confidence, "label": kp.label}
                    for kp in pose.keypoints
                ],
                "bbox": pose.bbox,
                "confidence": pose.confidence,
                "person_id": pose.person_id
            }
            for pose in detection.poses
        ])

        objects_json = json.dumps([
            {
                "class_name": obj.class_name,
                "confidence": obj.confidence,
                "bbox": obj.bbox
            }
            for obj in detection.objects
        ])

        # Crear incidente
        incident = Incident(
            camera_id=camera_id,
            organization_id=organization_id,
            description=f"{description} (Confianza: {detection.confidence:.2%})",
            confidence=detection.confidence,
            timestamp=detection.timestamp,
            # Campos extendidos (asumiendo que ya se agregaron a la tabla)
            # incident_type=detection.behavior_type.value,
            # severity=severity.value,
            # detected_objects=objects_json,
            # pose_data=poses_json,
            # is_acknowledged=0
        )

        db.add(incident)
        db.commit()
        db.refresh(incident)

        self.detection_count += 1

        return incident

    def start_simulation(self, config: SimulationConfig):
        """Inicia la simulación continua"""
        self.config = config
        self.is_running = True
        print(f"🎬 Simulación iniciada para cámara {config.camera_id}")

    def stop_simulation(self):
        """Detiene la simulación"""
        self.is_running = False
        print(f"⏹️  Simulación detenida. Total detecciones: {self.detection_count}")

    def get_status(self) -> Dict:
        """Obtiene el estado actual de la simulación"""
        return {
            "is_running": self.is_running,
            "detections_generated": self.detection_count,
            "config": self.config.dict() if self.config else None
        }


# Instancia global del simulador
simulator = DetectionSimulator()


def get_simulator() -> DetectionSimulator:
    """Obtener instancia del simulador"""
    return simulator
