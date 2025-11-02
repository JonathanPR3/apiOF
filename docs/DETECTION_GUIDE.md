# Sistema de Detección de Comportamientos Delictivos

Guía completa para usar el sistema de detección y notificaciones en tiempo real.

## Características

- **5 Tipos de comportamientos detectables:**
  1. Forzado de cerradura
  2. Agresión a puerta
  3. Escalado a ventana
  4. Arrojamiento de objetos
  5. Vista prolongada cerca de ventana/puerta

- **Notificaciones en tiempo real** vía WebSocket
- **Simulador de detecciones** para pruebas
- **API REST completa** para gestión de incidentes
- **Integración con Flutter** lista para usar

---

## Instalación y Configuración

### 1. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 2. (Opcional) Extender base de datos

Si quieres almacenar información adicional de detección en la tabla `incidents`:

```bash
mysql -u root -p < add_detection_fields_migration.sql
```

> **Nota:** El sistema funciona sin esta migración, pero con ella podrás almacenar más detalles de las detecciones.

### 3. Iniciar el servidor

```bash
python main.py
```

o con uvicorn:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

## Endpoints Principales

### Autenticación

Primero necesitas un token JWT:

```bash
POST /auth/login
{
  "email": "usuario@ejemplo.com",
  "password": "tu_password"
}
```

Respuesta:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "expires_in": 86400,
  "user": {...}
}
```

---

## 1. Sistema de Simulación

### Iniciar simulación de detecciones

```bash
POST /api/detection/simulation/start
Authorization: Bearer {token}

{
  "camera_id": 1,
  "interval_seconds": 30,
  "behavior_types": [
    "forzado_cerradura",
    "agresion_puerta",
    "escalado_ventana"
  ],
  "min_confidence": 0.7,
  "max_confidence": 0.95,
  "enabled": true
}
```

Esto generará detecciones aleatorias cada 30 segundos.

### Detener simulación

```bash
POST /api/detection/simulation/stop
Authorization: Bearer {token}
```

### Ver estado de simulación

```bash
GET /api/detection/simulation/status
Authorization: Bearer {token}
```

---

## 2. Gestión de Incidentes

### Listar incidentes

```bash
GET /api/detection/incidents?camera_id=1&limit=50&offset=0
Authorization: Bearer {token}
```

Parámetros opcionales:
- `camera_id`: Filtrar por cámara
- `start_date`: Fecha inicio (ISO 8601)
- `end_date`: Fecha fin (ISO 8601)
- `is_acknowledged`: true/false
- `limit`: Cantidad máxima (máx 200)
- `offset`: Para paginación

### Ver detalle de un incidente

```bash
GET /api/detection/incidents/{incident_id}
Authorization: Bearer {token}
```

### Reconocer/revisar un incidente

```bash
POST /api/detection/incidents/{incident_id}/acknowledge
Authorization: Bearer {token}

{
  "status": "confirmado",
  "notes": "Falsa alarma, era el propietario"
}
```

Estados disponibles:
- `detectado`
- `en_proceso`
- `confirmado`
- `falsa_alarma`

### Estadísticas de incidentes

```bash
GET /api/detection/incidents/stats/summary?days=7
Authorization: Bearer {token}
```

---

## 3. WebSocket para Notificaciones en Tiempo Real

### Conectar desde Flutter (Dart)

```dart
import 'package:web_socket_channel/web_socket_channel.dart';

class NotificationService {
  WebSocketChannel? _channel;

  void connect(String token) {
    final wsUrl = 'ws://tu-servidor:8000/ws/notifications?token=$token';

    _channel = WebSocketChannel.connect(Uri.parse(wsUrl));

    _channel!.stream.listen(
      (message) {
        final data = jsonDecode(message);

        if (data['type'] == 'new_incident') {
          // Mostrar notificación
          _showNotification(data['data']);
        } else if (data['type'] == 'incident_update') {
          // Actualizar UI
          _updateIncident(data['data']);
        }
      },
      onError: (error) => print('WebSocket error: $error'),
      onDone: () => print('WebSocket closed'),
    );
  }

  void _showNotification(Map<String, dynamic> incident) {
    // Usar flutter_local_notifications
    print('Nuevo incidente: ${incident['title']}');
    print('Cámara: ${incident['camera_alias']}');
    print('Tipo: ${incident['behavior_type']}');
    print('Confianza: ${incident['confidence']}');
  }

  void disconnect() {
    _channel?.sink.close();
  }
}
```

### Estructura de mensajes WebSocket

#### Mensaje de conexión exitosa:
```json
{
  "type": "connected",
  "message": "Conectado al sistema de notificaciones",
  "user_id": 123,
  "organization_id": 1
}
```

#### Notificación de nuevo incidente:
```json
{
  "type": "new_incident",
  "data": {
    "incident_id": 45,
    "title": "⚠️ Incidente Detectado",
    "body": "Persona escalando hacia ventana detectada",
    "behavior_type": "escalado_ventana",
    "severity": "critica",
    "camera_id": 1,
    "camera_alias": "Cámara Entrada Principal",
    "confidence": 0.92,
    "timestamp": "2025-10-30T10:30:00Z",
    "image_url": null
  },
  "timestamp": "2025-10-30T10:30:00Z"
}
```

#### Actualización de incidente:
```json
{
  "type": "incident_update",
  "data": {
    "incident_id": 45,
    "update_type": "acknowledged",
    "data": {
      "status": "confirmado",
      "acknowledged_by": "Juan Pérez",
      "acknowledged_at": "2025-10-30T10:35:00Z"
    }
  },
  "timestamp": "2025-10-30T10:35:00Z"
}
```

---

## 4. Integración con Flutter

### Ejemplo completo de página de incidentes

```dart
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class IncidentsPage extends StatefulWidget {
  final String token;

  const IncidentsPage({Key? key, required this.token}) : super(key: key);

  @override
  _IncidentsPageState createState() => _IncidentsPageState();
}

class _IncidentsPageState extends State<IncidentsPage> {
  List<dynamic> incidents = [];
  bool isLoading = true;

  @override
  void initState() {
    super.initState();
    loadIncidents();
  }

  Future<void> loadIncidents() async {
    setState(() => isLoading = true);

    final response = await http.get(
      Uri.parse('http://tu-servidor:8000/api/detection/incidents?limit=50'),
      headers: {
        'Authorization': 'Bearer ${widget.token}',
      },
    );

    if (response.statusCode == 200) {
      setState(() {
        incidents = jsonDecode(response.body);
        isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (isLoading) {
      return Center(child: CircularProgressIndicator());
    }

    return ListView.builder(
      itemCount: incidents.length,
      itemBuilder: (context, index) {
        final incident = incidents[index];
        return IncidentCard(incident: incident);
      },
    );
  }
}

class IncidentCard extends StatelessWidget {
  final Map<String, dynamic> incident;

  const IncidentCard({Key? key, required this.incident}) : super(key: key);

  Color getSeverityColor(String severity) {
    switch (severity) {
      case 'baja': return Colors.blue;
      case 'media': return Colors.orange;
      case 'alta': return Colors.deepOrange;
      case 'critica': return Colors.red;
      default: return Colors.grey;
    }
  }

  IconData getBehaviorIcon(String type) {
    switch (type) {
      case 'forzado_cerradura': return Icons.lock_open;
      case 'agresion_puerta': return Icons.warning;
      case 'escalado_ventana': return Icons.stairs;
      case 'arrojamiento_objetos': return Icons.sports_baseball;
      case 'vista_prolongada': return Icons.remove_red_eye;
      default: return Icons.info;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: getSeverityColor(incident['severity']),
          child: Icon(
            getBehaviorIcon(incident['behavior_type']),
            color: Colors.white,
          ),
        ),
        title: Text(
          incident['description'] ?? 'Incidente detectado',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Cámara: ${incident['camera_alias'] ?? 'N/A'}'),
            Text('Confianza: ${(incident['confidence'] * 100).toStringAsFixed(1)}%'),
            Text('Fecha: ${incident['timestamp']}'),
          ],
        ),
        trailing: Icon(Icons.arrow_forward_ios),
        onTap: () {
          // Navegar a detalles
          Navigator.push(
            context,
            MaterialPageRoute(
              builder: (context) => IncidentDetailPage(
                incidentId: incident['id'],
              ),
            ),
          );
        },
      ),
    );
  }
}
```

---

## 5. Ejemplo de Flujo Completo

### Paso 1: Iniciar simulación
```bash
curl -X POST http://localhost:8000/api/detection/simulation/start \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "interval_seconds": 10,
    "min_confidence": 0.7,
    "max_confidence": 0.95
  }'
```

### Paso 2: Conectar WebSocket desde Flutter
```dart
final ws = NotificationService();
ws.connect(token);
```

### Paso 3: Recibir notificaciones automáticamente
La app Flutter recibirá notificaciones cada 10 segundos con nuevos incidentes.

### Paso 4: Ver lista de incidentes
```bash
curl http://localhost:8000/api/detection/incidents \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Paso 5: Reconocer un incidente
```bash
curl -X POST http://localhost:8000/api/detection/incidents/1/acknowledge \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "confirmado",
    "notes": "Verificado por operador"
  }'
```

---

## 6. Estado de Conexiones WebSocket

Puedes verificar cuántos clientes están conectados:

```bash
GET /api/detection/connections/status
Authorization: Bearer {token}
```

Respuesta:
```json
{
  "organization_id": 1,
  "total_connections": 3,
  "connected_users": [123, 456, 789]
}
```

---

## 7. Cuando integres YOLO Pose + Random Forest

Cuando tengas listo tu modelo de detección, solo necesitas:

1. Reemplazar la función `generate_detection()` en `detection_service.py`
2. En lugar de generar datos aleatorios, procesarás el frame real con YOLO Pose
3. Extraerás los keypoints reales de la pose
4. Pasarás los features al Random Forest para clasificar el comportamiento
5. El resto del flujo (crear incidente, notificar) permanece igual

Ejemplo básico:

```python
def detect_from_frame(self, frame):
    # 1. YOLO Pose
    results = yolo_model(frame)
    keypoints = results[0].keypoints

    # 2. Extraer features para Random Forest
    features = extract_pose_features(keypoints)

    # 3. Clasificar comportamiento
    behavior = rf_model.predict(features)
    confidence = rf_model.predict_proba(features).max()

    # 4. Crear detección
    detection = DetectionData(
        behavior_type=BehaviorType(behavior),
        confidence=confidence,
        poses=[convert_to_pose(keypoints)],
        objects=extract_objects(results),
        timestamp=datetime.now()
    )

    return detection
```

---

## Estructura de Archivos Creados

```
vigilancia-api/
├── detection_models.py              # Modelos Pydantic
├── detection_service.py             # Simulador de detecciones
├── detection_endpoints.py           # Endpoints REST y WebSocket
├── notification_service.py          # Manager de notificaciones
├── add_detection_fields_migration.sql  # Migración SQL opcional
└── DETECTION_GUIDE.md              # Esta guía
```

---

## Próximos Pasos

1. Ejecutar la migración SQL si deseas almacenar más datos
2. Iniciar el servidor
3. Probar la simulación
4. Implementar la integración en Flutter
5. Cuando tengas YOLO Pose listo, reemplazar el simulador

---

## Soporte

Para más información sobre los endpoints, visita:
- Documentación interactiva: `http://localhost:8000/docs`
- Estado del servidor: `http://localhost:8000/health`
