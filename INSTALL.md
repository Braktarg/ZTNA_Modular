# 📦 Guía de Instalación y Ejecución - Sistema ZTNA

## 📋 Tabla de Contenidos

1. [Requisitos Previos](#requisitos-previos)
2. [Instalación con Docker Compose](#instalación-con-docker-compose-recomendado)
3. [Instalación Manual](#instalación-manual)
4. [Configuración Inicial](#configuración-inicial)
5. [Verificación de Instalación](#verificación-de-instalación)
6. [Configuración de SSL/TLS](#configuración-de-ssltls)
7. [Primeros Pasos](#primeros-pasos)
8. [Solución de Problemas](#solución-de-problemas)

---

## 🔧 Requisitos Previos

### Requisitos de Sistema

| Componente | Mínimo | Recomendado |
|------------|--------|-------------|
| **Sistema Operativo** | Windows 10/11, Linux (Ubuntu 20.04+), macOS 12+ | Linux (Ubuntu 22.04+) |
| **RAM** | 8GB | 16GB |
| **Disco** | 50GB libres | 100GB libres |
| **CPU** | 4 núcleos | 8+ núcleos |
| **Red** | Conexión estable | Conexión de alta velocidad |

### Software Requerido

#### Opción A: Docker (Recomendado)
- **Docker:** Versión 20.10 o superior
- **Docker Compose:** Versión 1.29 o superior

Verificar instalación:
```bash
docker --version
docker-compose --version
```

#### Opción B: Python Directo
- **Python:** 3.8 o superior
- **pip:** Gestor de paquetes de Python

Verificar instalación:
```bash
python --version
pip --version
```

---

## 🐳 Instalación con Docker Compose (Recomendado)

### Paso 1: Clonar el Repositorio

```bash
git clone https://github.com/tu-usuario/ztna-modular.git
cd ztna-modular
```

### Paso 2: Configurar Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp env.example .env

# Editar .env con tus configuraciones
# (Opcional: configurar SSL/TLS, secrets, etc.)
```

### Paso 3: Iniciar Servicios

```bash
# Iniciar todos los servicios en segundo plano
docker-compose -f docker-compose.completo.yml up -d

# Ver logs en tiempo real
docker-compose -f docker-compose.completo.yml logs -f

# Ver logs de un servicio específico
docker-compose -f docker-compose.completo.yml logs -f edge-gateway
```

### Paso 4: Verificar Instalación

```bash
# Verificar que todos los servicios estén corriendo
python scripts/check_services.py

# O verificar manualmente
curl http://localhost:8000/health
curl http://localhost:8001/health
curl http://localhost:8003/health
```

### Paso 5: Detener Servicios

```bash
# Detener todos los servicios
docker-compose -f docker-compose.completo.yml down

# Detener y eliminar volúmenes (⚠️ elimina datos)
docker-compose -f docker-compose.completo.yml down -v
```

---

## 💻 Instalación Manual

### Paso 1: Clonar el Repositorio

```bash
git clone https://github.com/tu-usuario/ztna-modular.git
cd ztna-modular
```

### Paso 2: Crear Entorno Virtual (Recomendado)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### Paso 3: Instalar Dependencias

```bash
pip install -r requirements.txt
```

### Paso 4: Crear Directorios Necesarios

```bash
# Crear directorios de datos y logs
mkdir -p data logs ssl/certs
```

### Paso 5: Iniciar Servicios

Abre múltiples terminales y ejecuta cada servicio:

**Terminal 1 - Policy Engine:**
```bash
python policy_engine/main.py
```

**Terminal 2 - Risk Evaluator:**
```bash
python risk_evaluator/main.py
```

**Terminal 3 - IdP Connector:**
```bash
python idp_connector/main.py
```

**Terminal 4 - Audit Logger:**
```bash
python audit_logger/main.py
```

**Terminal 5 - AI Intelligence Hub:**
```bash
python ai_intelligence_hub/main.py
```

**Terminal 6 - Device Registry:**
```bash
python device_registry/main.py
```

**Terminal 7 - Dashboard:**
```bash
python dashboard/main.py
```

**Terminal 8 - Edge Gateway:**
```bash
python edge_gateway/main.py
```

### Alternativa: Script de Inicio Automático

```bash
# Windows (PowerShell)
.\scripts\start_all.py

# Linux/macOS
python scripts/start_all.py
```

---

## ⚙️ Configuración Inicial

### 1. Configurar Variables de Entorno

Crea un archivo `.env` en la raíz del proyecto:

```env
# JWT Secret (¡CAMBIAR EN PRODUCCIÓN!)
JWT_SECRET=tu-secret-super-seguro-aqui

# Configuración de Puertos
EDGE_GATEWAY_PORT=8000
POLICY_ENGINE_PORT=8001
RISK_EVALUATOR_PORT=8002
IDP_CONNECTOR_PORT=8003
AUDIT_LOGGER_PORT=8004
AI_INTELLIGENCE_HUB_PORT=8005
DEVICE_REGISTRY_PORT=8006
DASHBOARD_PORT=8007

# Configuración de Sesiones
MAX_CONCURRENT_SESSIONS=3
SESSION_IDLE_TIMEOUT=1800
SESSION_TTL=3600

# Multi-Tenant
DEFAULT_TENANT_ID=default

# SSL/TLS (Opcional)
EDGE_GATEWAY_SSL_ENABLED=false
IDP_CONNECTOR_SSL_ENABLED=false
FORCE_HTTPS=false
```

### 2. Usuarios por Defecto

El sistema crea automáticamente usuarios de prueba:

| Usuario | Contraseña | Rol |
|---------|------------|-----|
| `admin` | `admin123` | Administrador |
| `contador1` | `contador123` | Contador |
| `rrhh1` | `rrhh123` | RRHH |

⚠️ **IMPORTANTE:** Cambiar contraseñas en producción.

### 3. Configurar Políticas

Las políticas se encuentran en `policies/policies.yaml`. Puedes modificarlas según tus necesidades.

---

## 🔒 Configuración de SSL/TLS

### Opción 1: Script Automático (Recomendado)

```bash
# Generar certificados SSL/TLS
python scripts/configurar_ssl_python.py

# O con PowerShell (Windows)
.\scripts\configurar_ssl.ps1
```

### Opción 2: Manual

```bash
# Generar certificados
python scripts/generate_ssl_certs.py

# Verificar certificados
python scripts/verificar_ssl.py
```

### Activar HTTPS

1. Editar `.env`:
```env
EDGE_GATEWAY_SSL_ENABLED=true
IDP_CONNECTOR_SSL_ENABLED=true
FORCE_HTTPS=true

EDGE_GATEWAY_SSL_CERT=ssl/certs/edge_gateway.crt
EDGE_GATEWAY_SSL_KEY=ssl/certs/edge_gateway.key
IDP_CONNECTOR_SSL_CERT=ssl/certs/idp_connector.crt
IDP_CONNECTOR_SSL_KEY=ssl/certs/idp_connector.key
```

2. Reiniciar servicios

---

## ✅ Verificación de Instalación

### 1. Health Check de Servicios

```bash
python scripts/check_services.py
```

**Resultado esperado:**
```
✓ Policy Engine (puerto 8001): OK - Status 200
✓ Risk Evaluator (puerto 8002): OK - Status 200
✓ IdP Connector (puerto 8003): OK - Status 200
✓ Audit Logger (puerto 8004): OK - Status 200
✓ AI Intelligence Hub (puerto 8005): OK - Status 200
✓ Device Registry (puerto 8006): OK - Status 200
✓ Dashboard (puerto 8007): OK - Status 200
✓ Edge Gateway (puerto 8000): OK - Status 200
```

### 2. Prueba de Autenticación

```bash
# Autenticación básica
curl -X POST http://localhost:8003/ \
  -H "Content-Type: application/json" \
  -d '{
    "action": "authenticate",
    "username": "admin",
    "password": "admin123"
  }'
```

**Resultado esperado:**
```json
{
  "success": true,
  "jwt_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "session_id": "uuid-here",
  "refresh_token": "refresh-token-here"
}
```

### 3. Prueba de Acceso a Recurso Protegido

```bash
# Usar el JWT_TOKEN obtenido anteriormente
curl http://localhost:8000/protected/resource \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### 4. Ejecutar Suite de Pruebas

```bash
# Pruebas con entradas válidas
python scripts/test_sistema_valido.py

# Pruebas de penetración (opcional)
python scripts/pentest_ztna.py
```

---

## 🚀 Primeros Pasos

### 1. Acceder al Dashboard

Abre tu navegador y visita:
```
http://localhost:8007
```

### 2. Configurar MFA para un Usuario

```bash
# 1. Configurar MFA
curl -X POST http://localhost:8003/ \
  -H "Content-Type: application/json" \
  -d '{
    "action": "setup_mfa",
    "user_id": "admin"
  }'

# 2. Escanear QR code con app autenticadora (Google Authenticator, Authy)
# 3. Habilitar MFA con código de verificación
curl -X POST http://localhost:8003/ \
  -H "Content-Type: application/json" \
  -d '{
    "action": "enable_mfa",
    "user_id": "admin",
    "verification_code": "123456"
  }'
```

### 3. Registrar un Dispositivo

```bash
curl -X POST http://localhost:8006/register \
  -H "Content-Type: application/json" \
  -d '{
    "device_id": "device-001",
    "device_name": "Laptop Empresa",
    "device_type": "laptop",
    "os": "Windows 11",
    "edr_installed": true,
    "disk_encryption": true,
    "antivirus_installed": true,
    "patch_level": "current"
  }'
```

### 4. Crear una Política

```bash
curl -X POST http://localhost:8001/policies \
  -H "Content-Type: application/json" \
  -d '{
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
    ]
  }'
```

---

## 🔧 Solución de Problemas

### Problema 1: Servicios No Inician

**Síntomas:**
- Los servicios no responden en sus puertos
- Errores en los logs

**Solución:**
```bash
# Verificar que los puertos no estén en uso
netstat -ano | findstr :8000  # Windows
lsof -i :8000                 # Linux/macOS

# Verificar logs
docker-compose logs edge-gateway  # Docker
# O revisar logs en terminal donde se ejecuta el servicio
```

### Problema 2: Error de Base de Datos

**Síntomas:**
- Errores de SQLite
- "database is locked"

**Solución:**
```bash
# Eliminar bases de datos y recrear
rm -rf data/*.db  # Linux/macOS
del data\*.db     # Windows

# Reiniciar servicios
```

### Problema 3: IP Bloqueada por Rate Limiting

**Síntomas:**
- "IP bloqueada. Intente nuevamente en X segundos"

**Solución:**
```bash
# Opción 1: Esperar 5-10 minutos (el bloqueo expira automáticamente)
# Opción 2: Reiniciar IdP Connector
docker-compose restart idp-connector  # Docker
# O detener y reiniciar el proceso Python
```

### Problema 4: Certificados SSL No Funcionan

**Síntomas:**
- Errores de certificado
- Conexiones rechazadas

**Solución:**
```bash
# Regenerar certificados
python scripts/configurar_ssl_python.py

# Verificar certificados
python scripts/verificar_ssl.py

# Verificar configuración en .env
```

### Problema 5: Dependencias Faltantes

**Síntomas:**
- `ModuleNotFoundError`
- Import errors

**Solución:**
```bash
# Reinstalar dependencias
pip install -r requirements.txt

# Verificar instalación
pip list | grep -E "jwt|bcrypt|prometheus"
```

---

## 📊 Monitoreo

### Prometheus

Accede a Prometheus en `http://localhost:9090`

### Grafana

Accede a Grafana en `http://localhost:3000`
- Usuario: `admin`
- Contraseña: `admin123`

### Métricas de Servicios

Cada servicio expone métricas en:
- Policy Engine: `http://localhost:9091/metrics`
- Risk Evaluator: `http://localhost:9092/metrics`
- IdP Connector: `http://localhost:9093/metrics`
- Edge Gateway: `http://localhost:8000/metrics`

---

## 🔄 Actualización

### Actualizar desde Git

```bash
# Obtener última versión
git pull origin main

# Reinstalar dependencias si hay cambios
pip install -r requirements.txt

# Reiniciar servicios
docker-compose restart  # Docker
# O reiniciar procesos manualmente
```

---

## 📝 Notas Adicionales

### Desarrollo vs Producción

**Desarrollo:**
- SQLite para bases de datos
- HTTP (sin SSL)
- Logs en consola
- Usuarios de prueba

**Producción:**
- PostgreSQL/MySQL para bases de datos
- HTTPS obligatorio
- Logs en archivos/centralizados
- Usuarios reales con contraseñas seguras
- Certificados SSL válidos (no self-signed)

### Backup

```bash
# Crear backup manual
python scripts/backup_system.py --create

# Configurar backup automático (cron job)
# Ver scripts/backup_system.py para más detalles
```

---

## 🆘 Soporte

Si encuentras problemas:

1. Revisa los [logs](logs/) del sistema
2. Consulta la [documentación](README.md)
3. Abre un [Issue](https://github.com/tu-usuario/ztna-modular/issues) en GitHub

---

**Última actualización:** 2025-12-04

