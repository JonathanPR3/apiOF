"""
Servicio de notificaciones en tiempo real con WebSockets
"""

import asyncio
import json
from typing import Dict, Set, Optional, List
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.models.detection_models import NotificationPayload, WebSocketMessage, BehaviorType, IncidentSeverity
from app.database import Incident, Camera, Organization


class ConnectionManager:
    """
    Administrador de conexiones WebSocket
    Maneja múltiples clientes conectados por organización
    """

    def __init__(self):
        # Estructura: {organization_id: {user_id: [websocket1, websocket2, ...]}}
        self.active_connections: Dict[int, Dict[int, List[WebSocket]]] = {}
        self.connection_metadata: Dict[WebSocket, Dict] = {}

    async def connect(
        self,
        websocket: WebSocket,
        user_id: int,
        organization_id: int,
        device_id: Optional[str] = None
    ):
        """Conectar un nuevo cliente WebSocket"""
        await websocket.accept()

        # Inicializar estructura si no existe
        if organization_id not in self.active_connections:
            self.active_connections[organization_id] = {}

        if user_id not in self.active_connections[organization_id]:
            self.active_connections[organization_id][user_id] = []

        # Agregar conexión
        self.active_connections[organization_id][user_id].append(websocket)

        # Guardar metadata
        self.connection_metadata[websocket] = {
            "user_id": user_id,
            "organization_id": organization_id,
            "device_id": device_id,
            "connected_at": datetime.now()
        }

        print(f"✅ WebSocket conectado: User {user_id}, Org {organization_id}, Device {device_id}")

    def disconnect(self, websocket: WebSocket):
        """Desconectar un cliente WebSocket"""
        if websocket not in self.connection_metadata:
            return

        metadata = self.connection_metadata[websocket]
        user_id = metadata["user_id"]
        organization_id = metadata["organization_id"]

        # Remover conexión
        if organization_id in self.active_connections:
            if user_id in self.active_connections[organization_id]:
                if websocket in self.active_connections[organization_id][user_id]:
                    self.active_connections[organization_id][user_id].remove(websocket)

                # Limpiar si no hay más conexiones
                if not self.active_connections[organization_id][user_id]:
                    del self.active_connections[organization_id][user_id]

            if not self.active_connections[organization_id]:
                del self.active_connections[organization_id]

        # Limpiar metadata
        del self.connection_metadata[websocket]

        print(f"❌ WebSocket desconectado: User {user_id}, Org {organization_id}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Enviar mensaje a un WebSocket específico"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            print(f"Error enviando mensaje personal: {e}")
            self.disconnect(websocket)

    async def send_to_user(self, user_id: int, organization_id: int, message: str):
        """Enviar mensaje a todas las conexiones de un usuario"""
        if organization_id not in self.active_connections:
            return

        if user_id not in self.active_connections[organization_id]:
            return

        disconnected = []
        for websocket in self.active_connections[organization_id][user_id]:
            try:
                await websocket.send_text(message)
            except Exception as e:
                print(f"Error enviando a user {user_id}: {e}")
                disconnected.append(websocket)

        # Limpiar conexiones muertas
        for ws in disconnected:
            self.disconnect(ws)

    async def broadcast_to_organization(self, organization_id: int, message: str):
        """Enviar mensaje a todos los usuarios de una organización"""
        if organization_id not in self.active_connections:
            return

        disconnected = []
        for user_id, websockets in self.active_connections[organization_id].items():
            for websocket in websockets:
                try:
                    await websocket.send_text(message)
                except Exception as e:
                    print(f"Error broadcasting a org {organization_id}: {e}")
                    disconnected.append(websocket)

        # Limpiar conexiones muertas
        for ws in disconnected:
            self.disconnect(ws)

    async def broadcast_to_all(self, message: str):
        """Enviar mensaje a todos los clientes conectados"""
        disconnected = []
        for org_id in self.active_connections:
            for user_id, websockets in self.active_connections[org_id].items():
                for websocket in websockets:
                    try:
                        await websocket.send_text(message)
                    except Exception as e:
                        print(f"Error broadcasting: {e}")
                        disconnected.append(websocket)

        # Limpiar conexiones muertas
        for ws in disconnected:
            self.disconnect(ws)

    def get_connected_users(self, organization_id: int) -> List[int]:
        """Obtener lista de usuarios conectados de una organización"""
        if organization_id not in self.active_connections:
            return []
        return list(self.active_connections[organization_id].keys())

    def get_connection_count(self, organization_id: Optional[int] = None) -> int:
        """Obtener cantidad de conexiones activas"""
        if organization_id is None:
            # Total de conexiones
            total = 0
            for org_users in self.active_connections.values():
                for user_connections in org_users.values():
                    total += len(user_connections)
            return total
        else:
            # Conexiones de una organización
            if organization_id not in self.active_connections:
                return 0
            count = 0
            for user_connections in self.active_connections[organization_id].values():
                count += len(user_connections)
            return count


class NotificationManager:
    """
    Administrador de notificaciones
    Genera y envía notificaciones de incidentes
    """

    def __init__(self, connection_manager: ConnectionManager):
        self.connection_manager = connection_manager

    async def notify_new_incident(
        self,
        db: Session,
        incident: Incident
    ):
        """Notificar sobre un nuevo incidente detectado"""

        # Obtener información de la cámara
        camera = db.query(Camera).filter(Camera.id == incident.camera_id).first()
        camera_alias = camera.alias if camera else f"Cámara {incident.camera_id}"

        # Crear payload de notificación
        payload = NotificationPayload(
            incident_id=incident.id,
            title=f"⚠️ Incidente Detectado",
            body=incident.description or "Comportamiento sospechoso detectado",
            behavior_type=BehaviorType.VISTA_PROLONGADA,  # Default, idealmente leer de incident
            severity=IncidentSeverity.MEDIA,  # Default, idealmente leer de incident
            camera_id=incident.camera_id,
            camera_alias=camera_alias,
            confidence=incident.confidence or 0.0,
            timestamp=incident.timestamp,
            image_url=incident.s3_video_url  # Por ahora usamos video_url
        )

        # Crear mensaje WebSocket
        ws_message = WebSocketMessage(
            type="new_incident",
            data=payload.dict(),
            timestamp=datetime.now()
        )

        # Enviar a todos los usuarios de la organización
        await self.connection_manager.broadcast_to_organization(
            organization_id=incident.organization_id,
            message=ws_message.json()
        )

        print(f"📢 Notificación enviada: Incidente {incident.id} a Org {incident.organization_id}")

    async def notify_incident_update(
        self,
        incident_id: int,
        organization_id: int,
        update_type: str,
        data: Dict
    ):
        """Notificar sobre actualización de un incidente"""

        ws_message = WebSocketMessage(
            type="incident_update",
            data={
                "incident_id": incident_id,
                "update_type": update_type,
                "data": data
            },
            timestamp=datetime.now()
        )

        await self.connection_manager.broadcast_to_organization(
            organization_id=organization_id,
            message=ws_message.json()
        )

    async def send_ping(self):
        """Enviar ping a todos los clientes para mantener conexión"""
        ws_message = WebSocketMessage(
            type="ping",
            data={"message": "keep-alive"},
            timestamp=datetime.now()
        )

        await self.connection_manager.broadcast_to_all(ws_message.json())

    async def notify_join_request_approved(
        self,
        user_id: int,
        organization_id: int,
        organization_name: str
    ):
        """Notificar a un usuario que su solicitud de unión fue aprobada"""

        # Primero intentar enviar a la organización anterior del usuario (si existe)
        # El usuario podría estar en cualquier organización, así que broadcast a todas
        message = json.dumps({
            "type": "join_request_approved",
            "message": f"Tu solicitud para unirte a {organization_name} ha sido aprobada",
            "organization_name": organization_name,
            "organization_id": organization_id,
            "data": {
                "user_id": user_id,
                "new_organization_id": organization_id
            }
        })

        # Enviar al usuario específico en todas las organizaciones donde esté conectado
        for org_id in list(self.connection_manager.active_connections.keys()):
            await self.connection_manager.send_to_user(
                user_id=user_id,
                organization_id=org_id,
                message=message
            )

        print(f"📢 Notificación enviada: Solicitud aprobada para User {user_id} en Org {organization_name}")

    async def notify_user_removed(
        self,
        user_id: int,
        organization_id: int,
        organization_name: str
    ):
        """Notificar a un usuario que fue removido de la organización"""

        message = json.dumps({
            "type": "organization_removed",
            "message": f"Has sido removido de {organization_name}",
            "organization_name": organization_name,
            "organization_id": organization_id
        })

        # Enviar al usuario en la organización de la que fue removido
        await self.connection_manager.send_to_user(
            user_id=user_id,
            organization_id=organization_id,
            message=message
        )

        print(f"📢 Notificación enviada: User {user_id} removido de Org {organization_name}")


# Instancias globales
connection_manager = ConnectionManager()
notification_manager = NotificationManager(connection_manager)


def get_connection_manager() -> ConnectionManager:
    """Obtener instancia del connection manager"""
    return connection_manager


def get_notification_manager() -> NotificationManager:
    """Obtener instancia del notification manager"""
    return notification_manager
