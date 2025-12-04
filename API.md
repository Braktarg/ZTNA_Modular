# 📡 Documentación de API - Sistema ZTNA

## 📋 Tabla de Contenidos

1. [IdP Connector API](#idp-connector-api)
2. [Edge Gateway API](#edge-gateway-api)
3. [Policy Engine API](#policy-engine-api)
4. [Risk Evaluator API](#risk-evaluator-api)
5. [Audit Logger API](#audit-logger-api)
6. [Device Registry API](#device-registry-api)
7. [AI Intelligence Hub API](#ai-intelligence-hub-api)

---

## 🔐 IdP Connector API

**Base URL:** `http://localhost:8003`

### Autenticación

#### POST `/` - Autenticar Usuario

Autentica un usuario y genera tokens JWT y refresh token.

**Request:**
```json
{
  "action": "authenticate",
  "username": "admin",
  "password": "admin123",
  "tenant_id": "default",
  "mfa_code": "123456",
  "device_id": "device-001"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "jwt_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "session_id": "uuid-here",
  "refresh_token": "refresh-token-here",
  "user": {
    "user_id": "admin",
    "username": "admin",
    "email": "admin@example.com",
    "roles": ["admin"],
    "groups": ["administrators"]
  }
}
```

**Response (401 Unauthorized):**
```json
{
  "success": false,
  "reason": "Credenciales inválidas"
}
```

### Validación de Sesión

#### POST `/` - Validar Sesión

Valida un token JWT y revalida el contexto de la sesión.

**Request:**
```json
{
  "action": "validate_session",
  "session_id": "uuid-here",
  "jwt_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response (200 OK):**
```json
{
  "valid": true,
  "session_id": "uuid-here",
  "user_id": "admin",
  "expires_at": "2025-12-04T12:00:00Z"
}
```

### MFA

#### POST `/` - Configurar MFA

Configura MFA para un usuario y genera QR code.

**Request:**
```json
{
  "action": "setup_mfa",
  "user_id": "admin"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "qr_code": "data:image/png;base64,iVBORw0KGgo...",
  "secret": "JBSWY3DPEHPK3PXP",
  "backup_codes": ["12345678", "87654321", ...]
}
```

#### POST `/` - Habilitar MFA

Habilita MFA después de verificar el código.

**Request:**
```json
{
  "action": "enable_mfa",
  "user_id": "admin",
  "verification_code": "123456"
}
```

### Refresh Token

#### POST `/` - Renovar Token

Renueva un access token usando un refresh token.

**Request:**
```json
{
  "action": "refresh_token",
  "refresh_token": "refresh-token-here"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "jwt_token": "new-jwt-token-here",
  "refresh_token": "new-refresh-token-here",
  "expires_in": 3600
}
```

### Health Check

#### GET `/health`

Verifica el estado del servicio.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "2025-12-04T00:00:00Z",
  "service": "ztna-idp-connector",
  "version": "1.0.0",
  "active_sessions": 5
}
```

---

## 🚪 Edge Gateway API

**Base URL:** `http://localhost:8000`

### Acceso a Recurso Protegido

#### GET `/protected/*`

Accede a un recurso protegido.

**Headers:**
```
Authorization: Bearer <JWT_TOKEN>
```

**Response (200 OK):**
```
Contenido del recurso protegido
```

**Response (401 Unauthorized):**
```json
{
  "error": "Unauthorized",
  "message": "Token inválido o expirado"
}
```

**Response (403 Forbidden):**
```json
{
  "error": "Forbidden",
  "message": "Acceso denegado por política"
}
```

### Health Check

#### GET `/health`

Verifica el estado del servicio.

**Response (200 OK):**
```json
{
  "status": "healthy",
  "service": "ztna-edge-gateway"
}
```

### Métricas

#### GET `/metrics`

Métricas Prometheus del servicio.

---

## 📋 Policy Engine API

**Base URL:** `http://localhost:8001`

### Evaluar Política

#### POST `/evaluate`

Evalúa una solicitud contra las políticas configuradas.

**Request:**
```json
{
  "user_id": "admin",
  "resource": "/contabilidad/reportes",
  "action": "read",
  "context": {
    "ip": "192.168.1.100",
    "device_id": "device-001",
    "risk_score": 35,
    "application": "contabilidad-app"
  },
  "tenant_id": "default"
}
```

**Response (200 OK):**
```json
{
  "decision": "ALLOW",
  "reason": "User has required role",
  "policy_id": "policy-001",
  "matched_rules": ["rule-001"]
}
```

### Crear Política

#### POST `/policies`

Crea una nueva política.

**Request:**
```json
{
  "policy_id": "policy-001",
  "name": "Acceso Contabilidad",
  "description": "Permite acceso a recursos de contabilidad",
  "rules": [
    {
      "resource": "/contabilidad/*",
      "action": "allow",
      "conditions": {
        "roles": ["contador"],
        "risk_level": ["LOW", "MEDIUM"]
      }
    }
  ],
  "tenant_id": "default"
}
```

### Actualizar Política

#### PUT `/policies`

Actualiza una política existente.

### Eliminar Política

#### DELETE `/policies?policy_id=policy-001`

Elimina una política.

---

## ⚠️ Risk Evaluator API

**Base URL:** `http://localhost:8002`

### Evaluar Riesgo

#### POST `/evaluate`

Evalúa el riesgo de una solicitud.

**Request:**
```json
{
  "user_id": "admin",
  "ip": "192.168.1.100",
  "device_id": "device-001",
  "location": {
    "country": "US",
    "city": "New York"
  },
  "context": {
    "time": "2025-12-04T10:00:00Z",
    "user_agent": "Mozilla/5.0..."
  },
  "tenant_id": "default"
}
```

**Response (200 OK):**
```json
{
  "risk_score": 35.0,
  "risk_level": "LOW",
  "factors": {
    "location": 10.0,
    "behavior": 15.0,
    "device": 5.0,
    "time": 5.0
  },
  "recommendations": []
}
```

### Estadísticas de Riesgo

#### GET `/stats`

Obtiene estadísticas de riesgo.

**Response (200 OK):**
```json
{
  "total_evaluations": 1000,
  "risk_level_distribution": {
    "LOW": 700,
    "MEDIUM": 250,
    "HIGH": 40,
    "CRITICAL": 10
  },
  "average_risk_score": 32.5
}
```

---

## 📝 Audit Logger API

**Base URL:** `http://localhost:8004`

### Registrar Evento

#### POST `/`

Registra un evento de auditoría.

**Request:**
```json
{
  "event_type": "ACCESS_GRANTED",
  "user_id": "admin",
  "resource": "/contabilidad/reportes",
  "ip": "192.168.1.100",
  "timestamp": "2025-12-04T10:00:00Z",
  "metadata": {
    "action": "read",
    "risk_score": 35
  }
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "event_id": "event-uuid-here",
  "timestamp": "2025-12-04T10:00:00Z"
}
```

### Buscar Eventos

#### GET `/search?user_id=admin&severity=HIGH`

Busca eventos de auditoría.

**Query Parameters:**
- `user_id` - ID del usuario
- `severity` - Severidad (LOW, MEDIUM, HIGH, CRITICAL)
- `start_time` - Fecha de inicio (ISO 8601)
- `end_time` - Fecha de fin (ISO 8601)

**Response (200 OK):**
```json
{
  "events": [
    {
      "event_id": "event-001",
      "event_type": "ACCESS_DENIED",
      "user_id": "admin",
      "timestamp": "2025-12-04T10:00:00Z",
      "severity": "HIGH"
    }
  ],
  "total": 1
}
```

### Estadísticas

#### GET `/stats`

Obtiene estadísticas de eventos.

---

## 📱 Device Registry API

**Base URL:** `http://localhost:8006`

### Registrar Dispositivo

#### POST `/register`

Registra un nuevo dispositivo.

**Request:**
```json
{
  "device_id": "device-001",
  "device_name": "Laptop Empresa",
  "device_type": "laptop",
  "os": "Windows 11",
  "edr_installed": true,
  "disk_encryption": true,
  "antivirus_installed": true,
  "patch_level": "current",
  "tenant_id": "default"
}
```

### Obtener Información de Dispositivo

#### GET `/device/{device_id}`

Obtiene información de un dispositivo.

**Response (200 OK):**
```json
{
  "device_id": "device-001",
  "device_name": "Laptop Empresa",
  "trust_score": 85,
  "trust_level": "HIGH",
  "status": "active",
  "last_seen": "2025-12-04T10:00:00Z"
}
```

### Actualizar Dispositivo

#### PUT `/update`

Actualiza información de un dispositivo.

---

## 🤖 AI Intelligence Hub API

**Base URL:** `http://localhost:8005`

### Evaluación Completa

#### POST `/`

Realiza una evaluación completa con IA.

**Request:**
```json
{
  "action": "evaluate",
  "user_id": "admin",
  "context": {
    "ip": "192.168.1.100",
    "device_id": "device-001",
    "risk_score": 35
  }
}
```

**Response (200 OK):**
```json
{
  "threat_level": "LOW",
  "anomaly_score": 0.15,
  "recommendations": []
}
```

### Perfil de Riesgo de Usuario

#### POST `/`

Obtiene el perfil de riesgo de un usuario.

**Request:**
```json
{
  "action": "user_profile",
  "user_id": "admin"
}
```

---

## 🔑 Autenticación

### Uso de Tokens JWT

Todas las APIs protegidas requieren un token JWT en el header:

```
Authorization: Bearer <JWT_TOKEN>
```

### Estructura del JWT

```json
{
  "user_id": "admin",
  "username": "admin",
  "roles": ["admin"],
  "groups": ["administrators"],
  "tenant_id": "default",
  "session_id": "uuid-here",
  "exp": 1733328000,
  "iat": 1733324400
}
```

---

## 📊 Códigos de Estado HTTP

| Código | Significado |
|--------|-------------|
| 200 | OK - Solicitud exitosa |
| 201 | Created - Recurso creado |
| 400 | Bad Request - Solicitud inválida |
| 401 | Unauthorized - No autenticado |
| 403 | Forbidden - No autorizado |
| 404 | Not Found - Recurso no encontrado |
| 429 | Too Many Requests - Rate limit excedido |
| 500 | Internal Server Error - Error del servidor |

---

## ⚠️ Rate Limiting

Algunos endpoints tienen rate limiting:
- **Autenticación:** 5 intentos por IP cada 5 minutos
- **Evaluaciones:** 100 solicitudes por minuto por usuario

**Response cuando se excede el límite (429):**
```json
{
  "error": "Rate limit exceeded",
  "message": "IP bloqueada. Intente nuevamente en 300 segundos"
}
```

---

**Última actualización:** 2025-12-04

