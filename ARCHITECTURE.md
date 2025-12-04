# 🏗️ Arquitectura del Sistema ZTNA

## 📋 Tabla de Contenidos

1. [Visión General](#visión-general)
2. [Arquitectura de Microservicios](#arquitectura-de-microservicios)
3. [Flujo de Datos](#flujo-de-datos)
4. [Componentes Principales](#componentes-principales)
5. [Comunicación entre Servicios](#comunicación-entre-servicios)
6. [Seguridad](#seguridad)
7. [Escalabilidad](#escalabilidad)
8. [Almacenamiento de Datos](#almacenamiento-de-datos)

---

## 🎯 Visión General

El sistema ZTNA está construido con una **arquitectura de microservicios** que implementa los principios de **Zero Trust**. Cada servicio tiene una responsabilidad específica y se comunica con otros servicios a través de APIs RESTful.

### Principios de Diseño

- ✅ **Separación de Responsabilidades** - Cada servicio tiene un propósito único
- ✅ **Escalabilidad Horizontal** - Servicios pueden escalarse independientemente
- ✅ **Alta Disponibilidad** - Servicios pueden fallar sin afectar todo el sistema
- ✅ **Seguridad por Capas** - Múltiples capas de seguridad
- ✅ **Observabilidad** - Monitoreo y logging completo

---

## 🏛️ Arquitectura de Microservicios

```
                    ┌─────────────────┐
                    │   Cliente/User  │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Edge Gateway   │ ◄─── Punto de Entrada
                    │   (Puerto 8000) │
                    └────────┬────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│IdP Connector │    │Policy Engine │    │Risk Evaluator│
│  (Puerto     │    │  (Puerto     │    │  (Puerto     │
│    8003)     │    │    8001)     │    │    8002)     │
└──────────────┘    └──────────────┘    └──────────────┘
        │                    │                    │
        │                    │                    │
        └────────────────────┼────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│Audit Logger  │    │AI Intelligence│   │Device Registry│
│  (Puerto     │    │     Hub      │    │  (Puerto     │
│    8004)     │    │  (Puerto     │    │    8006)     │
│              │    │    8005)     │    │              │
└──────────────┘    └──────────────┘    └──────────────┘
```

---

## 🔄 Flujo de Datos

### Flujo de Autenticación y Autorización

```
1. Cliente → Edge Gateway
   └─ Solicitud de acceso a recurso protegido

2. Edge Gateway → IdP Connector
   └─ Validar token JWT / Autenticar usuario

3. Edge Gateway → Risk Evaluator
   └─ Evaluar riesgo de la solicitud

4. Edge Gateway → Policy Engine
   └─ Evaluar políticas de acceso

5. Policy Engine → Device Registry
   └─ Verificar estado del dispositivo

6. Edge Gateway → Audit Logger
   └─ Registrar evento de acceso

7. Edge Gateway → Cliente
   └─ Permitir/Denegar acceso
```

### Flujo de Evaluación de Riesgo

```
1. Risk Evaluator recibe contexto:
   - IP del cliente
   - Ubicación geográfica
   - Dispositivo
   - Historial de usuario
   - Hora del día

2. Risk Evaluator calcula factores:
   - Location Risk Factor
   - Behavior Risk Factor
   - Device Risk Factor
   - Time Risk Factor

3. Risk Evaluator genera score:
   - LOW (0-40)
   - MEDIUM (41-70)
   - HIGH (71-90)
   - CRITICAL (91-100)

4. Risk Evaluator retorna decisión:
   - Permitir acceso
   - Requerir step-up authentication
   - Denegar acceso
```

---

## 🧩 Componentes Principales

### 1. Edge Gateway

**Responsabilidad:** Punto de entrada principal, proxy inverso, aplicación de políticas

**Funciones:**
- Intercepta todas las solicitudes
- Valida tokens JWT
- Evalúa políticas y riesgo
- Aplica decisiones de acceso
- Registra eventos de auditoría

**Puerto:** 8000  
**Métricas:** 9090 (Prometheus)

### 2. Policy Engine

**Responsabilidad:** Motor de evaluación de políticas de acceso contextual

**Funciones:**
- Evalúa políticas basadas en contexto
- Aplica reglas RBAC (Role-Based Access Control)
- Gestiona políticas dinámicamente
- Cachea evaluaciones para rendimiento

**Puerto:** 8001  
**Métricas:** 9091 (Prometheus)

### 3. Risk Evaluator

**Responsabilidad:** Evaluación de riesgo en tiempo real basada en contexto

**Funciones:**
- Calcula score de riesgo
- Analiza factores contextuales
- Detecta anomalías
- Identifica viajes imposibles
- Detecta VPNs/Proxies

**Puerto:** 8002  
**Métricas:** 9092 (Prometheus)

### 4. IdP Connector

**Responsabilidad:** Autenticación, autorización y gestión de identidades

**Funciones:**
- Autenticación de usuarios
- Gestión de sesiones
- MFA (Multi-Factor Authentication)
- Refresh tokens
- Multi-tenant support

**Puerto:** 8003  
**Métricas:** 9093 (Prometheus)

### 5. Audit Logger

**Responsabilidad:** Registro completo de eventos de seguridad y auditoría

**Funciones:**
- Registra todos los eventos
- Búsqueda y filtrado de eventos
- Estadísticas de acceso
- Alertas de seguridad

**Puerto:** 8004

### 6. AI Intelligence Hub

**Responsabilidad:** Análisis de amenazas con Machine Learning

**Funciones:**
- Detección de anomalías (SVM)
- Clasificación de amenazas
- Perfiles de riesgo de usuarios
- Análisis predictivo

**Puerto:** 8005

### 7. Device Registry

**Responsabilidad:** Registro y gestión de dispositivos confiables

**Funciones:**
- Registro de dispositivos
- Posture check
- Trust score de dispositivos
- Validación de dispositivos

**Puerto:** 8006

### 8. Dashboard

**Responsabilidad:** Interfaz web de administración (legacy)

**Puerto:** 8007

---

## 📡 Comunicación entre Servicios

### Protocolo de Comunicación

- **Protocolo:** HTTP/HTTPS
- **Formato:** JSON
- **Método:** RESTful APIs

### Ejemplo de Comunicación

**Edge Gateway → Policy Engine:**
```json
POST http://policy-engine:8001/evaluate
{
  "user_id": "user123",
  "resource": "/contabilidad/reportes",
  "action": "read",
  "context": {
    "ip": "192.168.1.100",
    "device_id": "device-001",
    "risk_score": 35
  },
  "tenant_id": "default"
}
```

**Policy Engine → Edge Gateway:**
```json
{
  "decision": "ALLOW",
  "reason": "User has required role",
  "policy_id": "policy-001"
}
```

---

## 🔒 Seguridad

### Capas de Seguridad

1. **Capa de Red:**
   - TLS/SSL para todas las comunicaciones
   - Firewall y segmentación de red

2. **Capa de Aplicación:**
   - Validación de tokens JWT
   - Rate limiting
   - Headers de seguridad

3. **Capa de Datos:**
   - Cifrado de datos sensibles
   - Hashing de contraseñas (bcrypt)
   - Parámetros preparados (SQL injection protection)

4. **Capa de Autenticación:**
   - MFA (Multi-Factor Authentication)
   - Session management seguro
   - Refresh tokens con rotación

### Principios Zero Trust Implementados

- ✅ **Never Trust, Always Verify** - Validación continua
- ✅ **Least Privilege** - Acceso mínimo necesario
- ✅ **Assume Breach** - Asume que la red está comprometida
- ✅ **Continuous Monitoring** - Monitoreo continuo
- ✅ **Microsegmentation** - Segmentación granular

---

## 📈 Escalabilidad

### Escalabilidad Horizontal

Cada servicio puede escalarse independientemente:

```yaml
# Ejemplo: Escalar Policy Engine
docker-compose up -d --scale policy-engine=3
```

### Load Balancing

Los servicios están diseñados para funcionar detrás de un load balancer:

```
                    ┌──────────────┐
                    │ Load Balancer│
                    └──────┬───────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│Policy Engine │  │Policy Engine │  │Policy Engine │
│  Instance 1  │  │  Instance 2  │  │  Instance 3  │
└──────────────┘  └──────────────┘  └──────────────┘
```

### Consideraciones de Escalabilidad

- **Stateless Services:** La mayoría de servicios son stateless
- **Session Storage:** Sesiones en memoria (migrar a Redis para producción)
- **Database:** SQLite para desarrollo (migrar a PostgreSQL/MySQL cluster)

---

## 💾 Almacenamiento de Datos

### Bases de Datos por Servicio

| Servicio | Base de Datos | Ubicación |
|----------|---------------|-----------|
| Policy Engine | `policy_engine.db` | `data/policy_engine.db` |
| Risk Evaluator | `risk_evaluator.db` | `data/risk_evaluator.db` |
| IdP Connector | `idp_connector.db` | `data/idp_connector.db` |
| Audit Logger | `audit_logger.db` | `data/audit_logger.db` |
| AI Intelligence Hub | `ai_hub.db` | `data/ai_hub.db` |
| Device Registry | `device_registry.db` | `data/device_registry.db` |

### Estructura de Datos

**IdP Connector:**
- `users` - Usuarios del sistema
- `sessions` - Sesiones activas
- `refresh_tokens` - Tokens de renovación
- `mfa_secrets` - Secretos MFA
- `tenants` - Tenants multi-tenant

**Policy Engine:**
- `policies` - Políticas de acceso
- `policy_evaluations` - Historial de evaluaciones
- `tenants` - Tenants multi-tenant

**Risk Evaluator:**
- `risk_evaluations` - Evaluaciones de riesgo
- `high_risk_alerts` - Alertas de alto riesgo
- `tenants` - Tenants multi-tenant

---

## 🔄 Flujos de Trabajo Principales

### 1. Autenticación de Usuario

```
Usuario → Edge Gateway → IdP Connector
                              │
                              ├─ Validar credenciales
                              ├─ Verificar MFA (si aplica)
                              ├─ Crear sesión
                              ├─ Generar JWT
                              └─ Generar refresh token
                              │
                              ▼
                    Respuesta con tokens
```

### 2. Acceso a Recurso Protegido

```
Cliente → Edge Gateway
            │
            ├─ Validar JWT
            ├─ Evaluar riesgo (Risk Evaluator)
            ├─ Evaluar políticas (Policy Engine)
            ├─ Verificar dispositivo (Device Registry)
            ├─ Registrar evento (Audit Logger)
            └─ Permitir/Denegar acceso
```

### 3. Evaluación de Políticas

```
Edge Gateway → Policy Engine
                    │
                    ├─ Cargar políticas del tenant
                    ├─ Evaluar reglas
                    ├─ Aplicar condiciones
                    └─ Retornar decisión
```

---

## 🎯 Patrones de Diseño Utilizados

- **API Gateway Pattern** - Edge Gateway como punto de entrada único
- **Microservices Pattern** - Servicios independientes y desacoplados
- **Circuit Breaker Pattern** - Protección contra fallos en cascada
- **Rate Limiting Pattern** - Control de tasa de solicitudes
- **Token-based Authentication** - JWT para autenticación stateless
- **Multi-Tenant Pattern** - Aislamiento de datos por tenant

---

## 📊 Observabilidad

### Métricas (Prometheus)

Cada servicio expone métricas en formato Prometheus:
- Contadores de eventos
- Histogramas de duración
- Gauges de estado

### Logging

- Logs estructurados en formato JSON
- Niveles: DEBUG, INFO, WARNING, ERROR
- Rotación de logs automática

### Tracing

- Identificación de solicitudes con request IDs
- Trazabilidad de eventos a través de servicios

---

**Última actualización:** 2025-12-04

