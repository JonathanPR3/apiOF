# Sistema de Detección de Comportamientos - Resumen

## ¡Sistema implementado exitosamente!

Has integrado un sistema completo de detección de comportamientos delictivos a tu API FastAPI.

---

## Archivos Creados

### 1. **detection_models.py**
- Modelos Pydantic para tus 5 tipos de comportamiento:
  - Forzado de cerradura
  - Agresión a puerta
  - Escalado a ventana
  - Arrojamiento de objetos
  - Vista prolongada
- Enums para severidad y estados
- Modelos para detecciones con poses y objetos

### 2. **detection_service.py**
- Simulador de detecciones aleatorias
- Genera poses con keypoints (preparado para YOLO Pose)
- Genera objetos detectados
- Crea incidentes automáticamente en la BD
- Listo para reemplazar con tu modelo real

### 3. **notification_service.py**
- WebSocket Manager para conexiones en tiempo real
- Notificación instantánea a Flutter
- Soporte para múltiples dispositivos por usuario
- Broadcast a toda la organización

### 4. **detection_endpoints.py**
- **POST** `/api/detection/simulation/start` - Iniciar simulación
- **POST** `/api/detection/simulation/stop` - Detener simulación
- **GET** `/api/detection/simulation/status` - Estado simulación
- **GET** `/api/detection/incidents` - Listar incidentes (con filtros)
- **GET** `/api/detection/incidents/{id}` - Detalles de incidente
- **POST** `/api/detection/incidents/{id}/acknowledge` - Reconocer incidente
- **GET** `/api/detection/incidents/stats/summary` - Estadísticas
- **WebSocket** `/ws/notifications` - Notificaciones en tiempo real

### 5. **add_detection_fields_migration.sql**
- Script SQL opcional para extender tabla `incidents`
- Agrega campos para tipo, severidad, pose_data, etc.
- Crea índices para mejor rendimiento

### 6. **DETECTION_GUIDE.md**
- Guía completa de uso
- Ejemplos de código Flutter
- Documentación de todos los endpoints
- Ejemplos curl para pruebas

---

## Cómo Empezar

### 1. Instalar dependencias actualizadas
```bash
pip install -r requirements.txt
```

### 2. (Opcional) Ejecutar migración SQL
```bash
mysql -u root -p < add_detection_fields_migration.sql
```

### 3. Iniciar servidor
```bash
python main.py
```

### 4. Probar la simulación

```bash
# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"tu@email.com","password":"password"}'

# Copiar el token y usarlo en los siguientes requests

# Iniciar simulación
curl -X POST http://localhost:8000/api/detection/simulation/start \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "camera_id": 1,
    "interval_seconds": 10,
    "min_confidence": 0.7,
    "max_confidence": 0.95
  }'

# Ver incidentes generados
curl http://localhost:8000/api/detection/incidents \
  -H "Authorization: Bearer TU_TOKEN"
```

---

## Integración con Flutter

### Conectar WebSocket
```dart
import 'package:web_socket_channel/web_socket_channel.dart';

final channel = WebSocketChannel.connect(
  Uri.parse('ws://tu-servidor:8000/ws/notifications?token=$token'),
);

channel.stream.listen((message) {
  final data = jsonDecode(message);
  if (data['type'] == 'new_incident') {
    // Mostrar notificación
    showNotification(data['data']);
  }
});
```

### Consumir API REST
```dart
final response = await http.get(
  Uri.parse('http://tu-servidor:8000/api/detection/incidents'),
  headers: {'Authorization': 'Bearer $token'},
);

final incidents = jsonDecode(response.body);
```

---

## Flujo de Trabajo

```
┌─────────────────────────────────────────────────────────┐
│  1. SIMULADOR (mientras desarrollas)                    │
│     - Genera detecciones aleatorias cada X segundos     │
│     - Crea incidentes en BD                             │
└─────────────────┬───────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────┐
│  2. INCIDENTE CREADO EN BD                              │
│     - camera_id, description, confidence                │
│     - timestamp automático                              │
└─────────────────┬───────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────┐
│  3. NOTIFICACIÓN EN TIEMPO REAL                         │
│     - WebSocket envía a todos los clientes conectados   │
│     - Flutter recibe notificación instantánea           │
└─────────────────┬───────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────┐
│  4. FLUTTER MUESTRA ALERTA                              │
│     - "Incidente detectado: Escalado a ventana"         │
│     - Usuario puede ver detalles                        │
│     - Usuario puede reconocer/revisar                   │
└─────────────────────────────────────────────────────────┘
```

---

## Cuando integres YOLO Pose + Random Forest

Solo necesitas modificar `detection_service.py`:

```python
# En lugar de generate_detection(), usa tu modelo real:

def detect_from_real_camera(self, frame):
    # 1. YOLO Pose detection
    yolo_results = self.yolo_model(frame)
    keypoints = yolo_results[0].keypoints

    # 2. Extract features para Random Forest
    features = self.extract_pose_features(keypoints)

    # 3. Clasificar comportamiento
    behavior_class = self.rf_model.predict([features])[0]
    confidence = self.rf_model.predict_proba([features]).max()

    # 4. Crear DetectionData (igual que ahora)
    detection = DetectionData(
        behavior_type=BehaviorType(behavior_class),
        confidence=confidence,
        poses=[self.convert_to_pose(keypoints)],
        objects=self.extract_objects(yolo_results),
        timestamp=datetime.now()
    )

    return detection
```

El resto del sistema (notificaciones, endpoints, Flutter) funcionará igual.

---

## Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    FLUTTER APP                              │
│  - Recibe notificaciones vía WebSocket                      │
│  - Consume API REST para listar/detalles                    │
│  - Reconoce incidentes                                      │
└──────────────┬──────────────────────┬───────────────────────┘
               │                      │
               │ WebSocket            │ HTTP REST
               │                      │
┌──────────────▼──────────────────────▼───────────────────────┐
│                    FASTAPI BACKEND                          │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  detection_endpoints.py                                │ │
│  │  - REST API                                            │ │
│  │  - WebSocket endpoint                                  │ │
│  └───┬────────────────────────────────────────────┬───────┘ │
│      │                                            │         │
│      ▼                                            ▼         │
│  ┌─────────────────────┐          ┌──────────────────────┐ │
│  │ detection_service.py│          │notification_service.py││
│  │ - Simulador         │          │ - WebSocket Manager  ││
│  │ - (o YOLO+RF real)  │────────▶ │ - Broadcast          ││
│  └─────────────────────┘          └──────────────────────┘ │
│            │                                                │
│            ▼                                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              MySQL Database                         │   │
│  │  - incidents                                        │   │
│  │  - cameras                                          │   │
│  │  - organizations                                    │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Endpoints Disponibles

### Autenticación
- `POST /auth/login` - Login
- `POST /auth/register` - Registro

### Detección y Simulación
- `POST /api/detection/simulation/start` - Iniciar simulación
- `POST /api/detection/simulation/stop` - Detener
- `GET /api/detection/simulation/status` - Estado

### Incidentes
- `GET /api/detection/incidents` - Listar (con filtros)
- `GET /api/detection/incidents/{id}` - Detalle
- `POST /api/detection/incidents/{id}/acknowledge` - Reconocer
- `GET /api/detection/incidents/stats/summary` - Estadísticas

### WebSocket
- `WS /ws/notifications?token={jwt}` - Notificaciones en tiempo real

### Estado
- `GET /health` - Estado del servidor
- `GET /api/detection/connections/status` - Conexiones WebSocket

---

## Características Implementadas

- [x] 5 tipos de comportamientos específicos
- [x] Simulador de detecciones con poses y objetos
- [x] WebSocket para notificaciones en tiempo real
- [x] API REST completa para gestión de incidentes
- [x] Filtros avanzados (cámara, fecha, reconocido)
- [x] Paginación de resultados
- [x] Estadísticas de incidentes
- [x] Sistema de reconocimiento de incidentes
- [x] Soporte multi-usuario y multi-organización
- [x] Soporte multi-dispositivo por usuario
- [x] Documentación completa
- [x] Ejemplos de código Flutter
- [x] Migración SQL opcional

---

## Próximos Pasos

1. **Probar la simulación** - Verifica que todo funciona
2. **Integrar en Flutter** - Usa los ejemplos de la guía
3. **Entrenar tu modelo** - YOLO Pose + Random Forest
4. **Reemplazar simulador** - Por tu modelo real
5. **(Opcional) FCM** - Para notificaciones push cuando app está cerrada

---

## Documentación

- **DETECTION_GUIDE.md** - Guía completa con ejemplos
- **http://localhost:8000/docs** - Swagger UI interactivo
- **http://localhost:8000/health** - Estado del servidor

---

## Soporte

El sistema está listo para usar. Comienza con la simulación y luego integra tu modelo YOLO Pose + Random Forest cuando esté listo.

¡Buena suerte con tu proyecto de vigilancia!
