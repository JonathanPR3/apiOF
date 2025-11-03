"""
Endpoints REST para detección de comportamientos e incidentes
"""

import asyncio
from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from app.database import get_db, Incident, Camera, User
from app.middleware.auth_middleware import get_current_user
from app.models.detection_models import (
    BehaviorType,
    IncidentSeverity,
    SimulationConfig,
    SimulationStatus,
    IncidentResponseExtended,
    IncidentListResponse,
    IncidentAcknowledge,
    DetectionStatus,
    IncidentFilter
)
from app.services.detection_service import get_simulator, DetectionSimulator
from app.services.notification_service import get_connection_manager, get_notification_manager


# Router para endpoints de detección
detection_router = APIRouter(prefix="/api/detection", tags=["Detection"])

# Router para WebSocket
ws_router = APIRouter(prefix="/ws", tags=["WebSocket"])


# ===============================
# ENDPOINTS DE SIMULACIÓN
# ===============================

@detection_router.post("/simulation/start")
async def start_simulation(
    config: SimulationConfig,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Iniciar simulación de detecciones

    Genera detecciones aleatorias para una cámara específica
    """
    # Verificar que la cámara existe y pertenece a la organización del usuario
    camera = db.query(Camera).filter(
        Camera.id == config.camera_id,
        Camera.organization_id == current_user["organization_id"]
    ).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Cámara no encontrada")

    simulator = get_simulator()

    # Detener simulación anterior si existe
    if simulator.is_running:
        simulator.stop_simulation()

    # Iniciar nueva simulación
    simulator.start_simulation(config)

    # Tarea en background para generar detecciones
    async def generate_detections():
        notification_manager = get_notification_manager()

        while simulator.is_running:
            # Generar detección
            detection = simulator.generate_detection()

            # Crear incidente en BD
            incident = simulator.create_incident_from_detection(
                db=db,
                camera_id=config.camera_id,
                organization_id=current_user["organization_id"],
                detection=detection
            )

            # Enviar notificación
            await notification_manager.notify_new_incident(db, incident)

            # Esperar intervalo configurado
            await asyncio.sleep(config.interval_seconds)

    # Ejecutar en background
    background_tasks.add_task(generate_detections)

    return {
        "message": "Simulación iniciada",
        "camera_id": config.camera_id,
        "config": config.dict()
    }


@detection_router.post("/simulation/stop")
async def stop_simulation(
    current_user: dict = Depends(get_current_user)
):
    """Detener simulación de detecciones"""
    simulator = get_simulator()

    if not simulator.is_running:
        raise HTTPException(status_code=400, detail="No hay simulación en curso")

    simulator.stop_simulation()

    return {
        "message": "Simulación detenida",
        "detections_generated": simulator.detection_count
    }


@detection_router.get("/simulation/status", response_model=SimulationStatus)
async def get_simulation_status(
    current_user: dict = Depends(get_current_user)
):
    """Obtener estado de la simulación"""
    simulator = get_simulator()
    status = simulator.get_status()

    return SimulationStatus(
        is_running=status["is_running"],
        camera_id=status["config"]["camera_id"] if status["config"] else None,
        detections_generated=status["detections_generated"],
        config=SimulationConfig(**status["config"]) if status["config"] else None
    )


# ===============================
# ENDPOINTS DE INCIDENTES
# ===============================

@detection_router.get("/incidents", response_model=IncidentListResponse)
async def get_incidents(
    camera_id: Optional[int] = Query(None, description="Filtrar por cámara"),
    start_date: Optional[datetime] = Query(None, description="Fecha inicio"),
    end_date: Optional[datetime] = Query(None, description="Fecha fin"),
    is_acknowledged: Optional[bool] = Query(None, description="Filtrar por reconocidos"),
    limit: int = Query(50, le=200, description="Cantidad máxima de resultados"),
    offset: int = Query(0, ge=0, description="Offset para paginación"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener lista de incidentes con filtros
    """
    query = db.query(Incident).filter(
        Incident.organization_id == current_user["organization_id"]
    )

    # Aplicar filtros
    if camera_id:
        query = query.filter(Incident.camera_id == camera_id)

    if start_date:
        query = query.filter(Incident.timestamp >= start_date)

    if end_date:
        query = query.filter(Incident.timestamp <= end_date)

    # Ordenar por fecha descendente
    query = query.order_by(desc(Incident.timestamp))

    # Paginación
    query = query.offset(offset).limit(limit)

    incidents = query.all()

    # Construir respuesta con datos de cámara
    result = []
    for incident in incidents:
        camera = db.query(Camera).filter(Camera.id == incident.camera_id).first()

        result.append(IncidentResponseExtended(
            id=incident.id,
            camera_id=incident.camera_id,
            camera_alias=camera.alias if camera else None,
            organization_id=incident.organization_id,
            behavior_type="otro",  # Por ahora, idealmente leer de BD
            severity="media",  # Por ahora, idealmente leer de BD
            confidence=incident.confidence or 0.0,
            description=incident.description,
            s3_video_url=incident.s3_video_url,
            s3_image_url=None,  # Por ahora
            timestamp=incident.timestamp,
            is_acknowledged=False,  # Por ahora
            status=DetectionStatus.DETECTADO
        ))

    # Mensaje si la lista está vacía
    message = None
    if len(result) == 0:
        message = "No hay incidentes registrados. Los incidentes aparecerán aquí cuando se detecten comportamientos sospechosos."

    return IncidentListResponse(
        incidents=result,
        total=len(result),
        organization_id=current_user["organization_id"],
        message=message
    )


@detection_router.get("/incidents/{incident_id}", response_model=IncidentResponseExtended)
async def get_incident_by_id(
    incident_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Obtener detalles de un incidente específico"""
    incident = db.query(Incident).filter(
        Incident.id == incident_id,
        Incident.organization_id == current_user["organization_id"]
    ).first()

    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")

    camera = db.query(Camera).filter(Camera.id == incident.camera_id).first()

    return IncidentResponseExtended(
        id=incident.id,
        camera_id=incident.camera_id,
        camera_alias=camera.alias if camera else None,
        organization_id=incident.organization_id,
        behavior_type="otro",
        severity="media",
        confidence=incident.confidence or 0.0,
        description=incident.description,
        s3_video_url=incident.s3_video_url,
        s3_image_url=None,
        timestamp=incident.timestamp,
        is_acknowledged=False,
        status=DetectionStatus.DETECTADO
    )


@detection_router.post("/incidents/{incident_id}/acknowledge")
async def acknowledge_incident(
    incident_id: int,
    ack_data: IncidentAcknowledge,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Reconocer/revisar un incidente

    Marca el incidente como revisado por un operador
    """
    incident = db.query(Incident).filter(
        Incident.id == incident_id,
        Incident.organization_id == current_user["organization_id"]
    ).first()

    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")

    # Actualizar descripción con notas
    if ack_data.notes:
        incident.description = f"{incident.description}\n\nNotas: {ack_data.notes}"

    db.commit()

    # Notificar actualización
    notification_manager = get_notification_manager()
    await notification_manager.notify_incident_update(
        incident_id=incident_id,
        organization_id=incident.organization_id,
        update_type="acknowledged",
        data={
            "status": ack_data.status.value,
            "acknowledged_by": current_user["name"],
            "acknowledged_at": datetime.now().isoformat()
        }
    )

    return {
        "message": "Incidente reconocido",
        "incident_id": incident_id,
        "status": ack_data.status.value
    }


@detection_router.get("/incidents/stats/summary")
async def get_incidents_summary(
    days: int = Query(7, ge=1, le=90, description="Días hacia atrás"),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Obtener resumen estadístico de incidentes
    """
    start_date = datetime.now() - timedelta(days=days)

    incidents = db.query(Incident).filter(
        Incident.organization_id == current_user["organization_id"],
        Incident.timestamp >= start_date
    ).all()

    # Calcular estadísticas
    total = len(incidents)
    by_camera = {}

    for incident in incidents:
        camera_id = incident.camera_id
        if camera_id not in by_camera:
            by_camera[camera_id] = 0
        by_camera[camera_id] += 1

    return {
        "period_days": days,
        "total_incidents": total,
        "incidents_by_camera": by_camera,
        "average_per_day": total / days if days > 0 else 0
    }


# ===============================
# WEBSOCKET ENDPOINT
# ===============================

@ws_router.websocket("/notifications")
async def websocket_notifications(
    websocket: WebSocket,
    token: str = Query(..., description="JWT token"),
    device_id: Optional[str] = Query(None, description="Device ID"),
    db: Session = Depends(get_db)
):
    """
    WebSocket para recibir notificaciones en tiempo real

    Cliente Flutter debe conectarse con JWT token
    """
    from app.services.auth_service import verify_token

    # Verificar token
    try:
        payload = verify_token(token)
        user_id = payload["user_id"]
        organization_id = payload["organization_id"]
    except Exception as e:
        await websocket.close(code=4001, reason="Token inválido")
        return

    # Conectar WebSocket
    connection_manager = get_connection_manager()
    await connection_manager.connect(websocket, user_id, organization_id, device_id)

    try:
        # Enviar mensaje de bienvenida
        await websocket.send_json({
            "type": "connected",
            "message": "Conectado al sistema de notificaciones",
            "user_id": user_id,
            "organization_id": organization_id
        })

        # Mantener conexión abierta
        while True:
            # Recibir mensajes del cliente (ej: ping, confirmaciones)
            data = await websocket.receive_text()

            # Echo para mantener conexión
            await websocket.send_json({
                "type": "echo",
                "data": data,
                "timestamp": datetime.now().isoformat()
            })

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
        print(f"Cliente desconectado: User {user_id}")
    except Exception as e:
        print(f"Error en WebSocket: {e}")
        connection_manager.disconnect(websocket)


@detection_router.get("/connections/status")
async def get_connections_status(
    current_user: dict = Depends(get_current_user)
):
    """Obtener estado de conexiones WebSocket"""
    connection_manager = get_connection_manager()

    return {
        "organization_id": current_user["organization_id"],
        "total_connections": connection_manager.get_connection_count(current_user["organization_id"]),
        "connected_users": connection_manager.get_connected_users(current_user["organization_id"])
    }
