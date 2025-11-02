# WebSockets Nivel Profesional - Seguridad y Resiliencia

Guía completa para implementar un sistema WebSocket robusto y seguro para producción.

---

## 1. SEGURIDAD DEL WEBSOCKET

### Problema
WebSockets pueden ser vulnerables a ataques

### A) WSS (WebSocket Secure) - OBLIGATORIO

**Qué es**: WebSocket sobre TLS/SSL (como HTTPS)

**Por qué**: Sin esto, toda la comunicación va en texto plano

**Cómo implementarlo**:
- Usar certificado SSL (Let's Encrypt gratis)
- Configurar `wss://` en lugar de `ws://`
- Nginx/Caddy como proxy reverso que maneje SSL

---

### B) Validación de Token en CADA mensaje

**Qué es**: No solo validar al conectar, sino periódicamente

**Por qué**: El token puede expirar durante la conexión

**Cómo implementarlo**:
- Token JWT con expiración corta (15-30 min)
- Refresh token para renovar sin desconectar
- Rechazar mensajes si el token expiró

---

### C) Rate Limiting

**Qué es**: Limitar cuántos mensajes puede enviar un cliente

**Por qué**: Prevenir flood/spam attacks

**Cómo implementarlo**:
- Máximo X mensajes por segundo por cliente
- Máximo Y conexiones simultáneas por usuario
- Desconectar automáticamente si se excede

---

### D) Validación de Origen (CORS)

**Qué es**: Verificar que el cliente viene de tu app

**Por qué**: Evitar que otros sitios web se conecten a tu WebSocket

**Cómo implementarlo**:
- Validar header `Origin`
- Lista blanca de dominios permitidos
- Rechazar conexiones no autorizadas

---

### E) Protección contra Injection

**Qué es**: Sanitizar todos los mensajes

**Por qué**: Evitar XSS, injection attacks

**Cómo implementarlo**:
- Validar estructura de mensajes (schema)
- Escapar caracteres especiales
- Usar Pydantic para validación estricta

---

## 2. MANEJO DE DESCONEXIONES

### Problema
Internet móvil es inestable, apps pasan a background

### A) Heartbeat/Ping-Pong

**Qué es**: Enviar "ping" periódico para verificar que el cliente está vivo

**Por qué**: Detectar conexiones muertas (zombie connections)

**Cómo implementarlo**:
- Servidor envía ping cada 30 segundos
- Cliente debe responder pong en <5 segundos
- Si no responde, cerrar conexión y liberar recursos

---

### B) Reconnection Automática (Cliente)

**Qué es**: La app intenta reconectar automáticamente

**Por qué**: Evitar que el usuario quede sin notificaciones

**Cómo implementarlo**:
- Exponential backoff: intentar cada 1s, 2s, 4s, 8s... hasta máximo
- Máximo 10 intentos, luego mostrar error al usuario
- Reconectar automáticamente cuando vuelva internet

---

### C) Estado de Conexión Visible

**Qué es**: Indicador en la app del estado del WebSocket

**Por qué**: Usuario sabe si está recibiendo notificaciones o no

**Cómo implementarlo**:
- Estados: Conectado ✅ / Reconectando 🔄 / Desconectado ❌
- Banner de advertencia si lleva >30s desconectado
- Botón manual "Reconectar"

---

## 3. CONFIABILIDAD DE MENSAJES

### Problema
Un mensaje puede perderse si hay desconexión justo al enviarlo

### A) Message Acknowledgment

**Qué es**: Cliente confirma que recibió el mensaje

**Por qué**: Servidor sabe si el mensaje llegó o no

**Cómo implementarlo**:
```
Flujo:
Servidor → Cliente: {id: 123, type: "new_incident", data: {...}}
Cliente → Servidor: {type: "ack", message_id: 123}
```
- Si no hay ACK en 5 segundos, reenviar
- Máximo 3 reintentos

---

### B) Message Queue (Cola de Mensajes)

**Qué es**: Almacenar mensajes no entregados

**Por qué**: Si el cliente está offline, guardar para cuando vuelva

**Cómo implementarlo**:
- Redis/RabbitMQ como cola persistente
- Al reconectar, enviar mensajes pendientes
- TTL (time to live): borrar mensajes después de 24h

---

### C) Idempotencia

**Qué es**: Recibir el mismo mensaje 2 veces no causa problemas

**Por qué**: Evitar duplicados en caso de reenvíos

**Cómo implementarlo**:
- Cada mensaje tiene ID único
- Cliente trackea IDs recibidos (últimos 100)
- Ignorar mensajes duplicados

---

### D) Sequence Numbers

**Qué es**: Numerar mensajes secuencialmente

**Por qué**: Detectar si faltó un mensaje

**Cómo implementarlo**:
- Servidor: msg_seq 1, 2, 3, 4...
- Cliente: si recibe 1, 2, 4 → falta el 3 → pedir reenvío
- Servidor mantiene buffer de últimos N mensajes

---

## 4. ESCALABILIDAD

### Problema
Si tienes múltiples servidores, ¿cómo saber a cuál está conectado cada usuario?

### A) Pub/Sub con Redis

**Qué es**: Sistema de mensajería entre servidores

**Por qué**: Sincronizar notificaciones entre múltiples instancias FastAPI

**Cómo implementarlo**:
```
Servidor A: Recibe detección → Publica en Redis channel "org_123"
Redis: Broadcast a todos los servidores suscritos
Servidor B: Recibe mensaje → Envía a sus clientes conectados de org_123
```

---

### B) Sticky Sessions (o Session Affinity)

**Qué es**: El mismo cliente siempre va al mismo servidor

**Por qué**: Simplifica manejo de estado

**Cómo implementarlo**:
- Load balancer (Nginx) rutea por IP o cookie
- Menos ideal para auto-scaling

---

### C) Stateless WebSockets

**Qué es**: No guardar estado en el servidor

**Por qué**: Permite cambiar de servidor sin problema

**Cómo implementarlo**:
- Estado en Redis/DB, no en memoria del servidor
- Cualquier servidor puede atender a cualquier cliente

---

## 5. MONITOREO Y OBSERVABILIDAD

### Problema
¿Cómo saber si el sistema está funcionando bien?

### A) Métricas

**Qué trackear**:
- Conexiones activas por organización
- Tasa de reconexiones (alta = problemas)
- Latencia de mensajes (tiempo envío → recepción)
- Mensajes perdidos/no confirmados
- Errores de autenticación

**Herramientas**: Prometheus, Grafana, DataDog

---

### B) Logging Estructurado

**Qué loguear**:
- Conexiones/desconexiones con user_id, IP, timestamp
- Errores de autenticación
- Mensajes enviados (sin datos sensibles)
- Tiempos de respuesta

**Formato**: JSON estructurado, no texto plano

---

### C) Alertas

**Cuándo alertar**:
- >50% de clientes desconectados de una org
- Latencia >5 segundos
- Errores >1% de conexiones
- WebSocket server caído

**Herramientas**: PagerDuty, Sentry

---

### D) Health Checks

**Qué es**: Endpoint para verificar salud del WebSocket

**Por qué**: Load balancer sabe si el servidor está OK

**Cómo implementarlo**:
- `GET /ws/health` → 200 si OK, 503 si problemas
- Verificar: BD conectada, Redis conectado, memoria OK

---

## 6. RESILIENCIA Y RECOVERY

### Problema
¿Qué pasa si el servidor se cae?

### A) Graceful Shutdown

**Qué es**: Cerrar conexiones ordenadamente al apagar servidor

**Por qué**: Evitar pérdida de mensajes, dar tiempo a reconectar

**Cómo implementarlo**:
- Al recibir SIGTERM: dejar de aceptar nuevas conexiones
- Enviar mensaje "server_shutdown" a clientes
- Esperar 5-10s para que reconecten a otro servidor
- Cerrar conexiones restantes

---

### B) Circuit Breaker

**Qué es**: Si un servicio falla repetidamente, dejar de intentarlo

**Por qué**: No saturar un servicio caído

**Cómo implementarlo**:
- Si BD falla 5 veces seguidas → "abrir circuito"
- Esperar 30s antes de reintentar
- Responder con error cached mientras tanto

---

### C) Fallback a HTTP Polling

**Qué es**: Si WebSocket falla, usar polling como backup

**Por qué**: Garantizar que el usuario recibe notificaciones

**Cómo implementarlo**:
- Si WebSocket no conecta después de N intentos
- Activar polling: `GET /api/detection/incidents?since=timestamp` cada 10s
- Menos eficiente, pero funciona

---

## 7. TESTING

### A) Pruebas de Carga

**Qué**: Simular miles de conexiones simultáneas

**Herramientas**: Artillery, k6, Locust

**Escenarios**: 1000, 5000, 10000 clientes simultáneos

---

### B) Pruebas de Caos (Chaos Engineering)

**Qué**: Simular fallos intencionalmente

**Escenarios**:
- Matar servidor WebSocket aleatoriamente
- Simular latencia de red (500ms, 1s)
- Desconectar BD por 5 segundos
- Cliente pierde conexión por 30s

---

### C) Pruebas de Seguridad

**Qué**: Intentar explotar vulnerabilidades

**Escenarios**:
- Conectar sin token
- Token expirado
- Enviar 10000 mensajes por segundo (flood)
- XSS/injection en mensajes

---

## PRIORIZACIÓN - QUÉ HACER PRIMERO

### CRÍTICO (Fase 1)
1. WSS (SSL/TLS) - seguridad básica
2. Heartbeat/ping-pong - detectar conexiones muertas
3. Reconnection automática en cliente - UX básica
4. Token refresh - evitar expiración durante uso
5. Rate limiting básico - protección DDoS

### IMPORTANTE (Fase 2)
6. Message acknowledgment - confiabilidad
7. Message queue (Redis) - mensajes no se pierden
8. Logging estructurado - debuguear problemas
9. Health checks - monitoreo básico
10. Graceful shutdown - deploys sin downtime

### AVANZADO (Fase 3)
11. Pub/Sub Redis - múltiples servidores
12. Métricas completas - observabilidad
13. Circuit breaker - resiliencia
14. Pruebas de carga - validar escala
15. Fallback a polling - backup plan

### OPCIONAL (Fase 4)
16. Sequence numbers
17. Chaos testing
18. Alerting avanzado
19. Compression de mensajes
20. Multi-región

---

## ARQUITECTURA PROFESIONAL COMPLETA

```
┌─────────────────────────────────────────────────────────┐
│                    LOAD BALANCER (Nginx)                │
│          SSL Termination + Health Checks                │
└──────────────────┬──────────────────┬───────────────────┘
                   │                  │
        ┌──────────▼─────────┐ ┌─────▼──────────┐
        │  FastAPI Server 1  │ │ FastAPI Server 2│
        │   WebSocket + API  │ │  WebSocket + API│
        └──────────┬─────────┘ └────────┬────────┘
                   │                    │
                   └──────────┬─────────┘
                              │
                   ┌──────────▼──────────┐
                   │   Redis Pub/Sub     │
                   │  + Message Queue    │
                   └──────────┬──────────┘
                              │
                   ┌──────────▼──────────┐
                   │   MySQL Database    │
                   │  (Incidentes, etc)  │
                   └─────────────────────┘

          ┌─────────────────────────────┐
          │   Monitoring Stack          │
          │  - Prometheus (métricas)    │
          │  - Grafana (dashboards)     │
          │  - Sentry (errores)         │
          └─────────────────────────────┘
```

---

## NOTAS ADICIONALES

### Diferencia WebSocket vs WebHook (Repaso rápido)

**WebSocket**: Conexión persistente bidireccional
- Analogía: Llamada telefónica
- Uso: Chats, notificaciones en tiempo real
- Tu caso: Notificaciones de incidentes a app móvil

**WebHook**: Notificación HTTP unidireccional
- Analogía: Correo postal
- Uso: Notificar eventos a sistemas externos
- Ejemplo: GitHub → Slack

---

## INTEGRACIÓN CON MODELO DE IA (YOLO + Random Forest)

El WebSocket se activa cuando:

1. Modelo de IA detecta comportamiento sospechoso
2. Servicio de IA hace POST a `/api/detection/real-time`
3. API crea incidente en BD
4. API llama a `notification_manager.notify_new_incident()`
5. NotificationManager envía mensaje por WebSocket
6. Todas las apps conectadas de esa organización reciben notificación instantánea

El WebSocket NO procesa video ni IA, solo envía notificaciones cuando ya hubo una detección.

---

Fecha de creación: 2025-11-02
Sistema: vigilancia-api
