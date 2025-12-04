# 🔐 Sistema ZTNA Modular - Zero Trust Network Access

[![Estado del Sistema](https://img.shields.io/badge/Estado-FUNCIONANDO-brightgreen)](https://github.com)
[![Versión](https://img.shields.io/badge/Versión-2.0.0-blue)](https://github.com)
[![Python](https://img.shields.io/badge/Python-3.8+-yellow)](https://python.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

> **Sistema Zero Trust Network Access (ZTNA) modular y escalable** que implementa el modelo de seguridad "Zero Trust" para control de acceso granular a recursos corporativos. Desarrollado para proporcionar seguridad avanzada en entornos de trabajo remoto y nube híbrida.

---

## 📋 Tabla de Contenidos

- [Características Principales](#-características-principales)
- [Arquitectura](#-arquitectura)
- [Tecnologías](#-tecnologías)
- [Requisitos](#-requisitos)
- [Instalación Rápida](#-instalación-rápida)
- [Uso](#-uso)
- [Documentación](#-documentación)
- [Seguridad](#-seguridad)
- [Contribuir](#-contribuir)
- [Licencia](#-licencia)

---

## ✨ Características Principales

### 🔒 Seguridad Zero Trust
- ✅ **Nunca confiar, siempre verificar** - Validación continua de identidad y contexto
- ✅ **Autenticación Multi-Factor (MFA)** - Soporte para TOTP con códigos de respaldo
- ✅ **Validación Contextual** - Evaluación de dispositivo, localización, riesgo y hora
- ✅ **Posture Check Continuo** - Verificación de salud y compliance de dispositivos
- ✅ **Microsegmentación** - Control de acceso granular por aplicación
- ✅ **Cifrado End-to-End** - TLS/SSL obligatorio para todas las comunicaciones

### 🏢 Modelo SaaS
- ✅ **Multi-Tenant** - Aislamiento completo de datos por tenant
- ✅ **Escalabilidad Horizontal** - Arquitectura de microservicios escalable
- ✅ **Orquestación Centralizada** - Gestión unificada de políticas y usuarios
- ✅ **Auditoría Completa** - Registro detallado de todos los eventos
- ✅ **Métricas y Monitoreo** - Integración con Prometheus y Grafana

### 🛡️ Protección Avanzada
- ✅ **Rate Limiting** - Protección contra fuerza bruta y DoS
- ✅ **Detección de VPN/Proxy** - Identificación de conexiones anónimas
- ✅ **Geolocalización** - Detección de ubicación y viajes imposibles
- ✅ **Step-up Authentication** - Re-autenticación para operaciones de alto riesgo
- ✅ **Session Management** - Gestión segura de sesiones con timeouts configurables
- ✅ **Refresh Tokens** - Renovación segura de tokens con rotación

### 🤖 Inteligencia Artificial
- ✅ **AI Intelligence Hub** - Análisis de amenazas con Machine Learning
- ✅ **Detección de Anomalías** - SVM para identificar comportamientos sospechosos
- ✅ **Clasificación de Amenazas** - Modelos ML para categorizar ataques
- ✅ **Perfiles de Riesgo** - Análisis de comportamiento de usuarios

---

## 🏗️ Arquitectura

El sistema está construido con una **arquitectura de microservicios** que permite escalabilidad, mantenibilidad y alta disponibilidad.

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Edge Gateway  │    │  Policy Engine  │    │ Risk Evaluator  │
│   (Puerta de    │◄──►│  (Motor de      │◄──►│  (Evaluador de  │
│    Entrada)     │    │   Políticas)    │    │    Riesgo)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ IdP Connector   │    │  Audit Logger   │    │ AI Intelligence │
│ (Conector de    │    │  (Registrador   │    │      Hub        │
│  Identidad)     │    │   de Auditoría) │    │  (Análisis ML)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐
│Device Registry  │    │   Dashboard     │
│(Registro de     │    │  (Interfaz Web) │
│ Dispositivos)   │    │                 │
└─────────────────┘    └─────────────────┘
```

### Microservicios

| Servicio | Puerto | Descripción |
|----------|--------|-------------|
| **Edge Gateway** | 8000 | Punto de entrada principal, proxy inverso y aplicación de políticas |
| **Policy Engine** | 8001 | Motor de evaluación de políticas de acceso contextual |
| **Risk Evaluator** | 8002 | Evaluación de riesgo en tiempo real basada en contexto |
| **IdP Connector** | 8003 | Autenticación, autorización y gestión de identidades |
| **Audit Logger** | 8004 | Registro completo de eventos de seguridad y auditoría |
| **AI Intelligence Hub** | 8005 | Análisis de amenazas con Machine Learning |
| **Device Registry** | 8006 | Registro y gestión de dispositivos confiables |
| **Dashboard** | 8007 | Interfaz web de administración (legacy) |

---

## 🛠️ Tecnologías

### Backend
- **Python 3.8+** - Lenguaje principal
- **SQLite** - Base de datos (desarrollo), migrable a PostgreSQL/MySQL
- **Docker** - Containerización
- **Docker Compose** - Orquestación de servicios

### Seguridad
- **JWT** - Tokens de autenticación
- **TLS/SSL** - Cifrado en tránsito
- **bcrypt** - Hashing de contraseñas
- **TOTP** - Autenticación de dos factores
- **cryptography** - Operaciones criptográficas

### Monitoreo y Observabilidad
- **Prometheus** - Métricas y monitoreo
- **Grafana** - Visualización de métricas
- **Logging** - Sistema de logs estructurado

### Machine Learning
- **scikit-learn** - Modelos SVM para detección de amenazas
- **pandas/numpy** - Procesamiento de datos

---

## 📦 Requisitos

### Requisitos Mínimos
- **Python:** 3.8 o superior
- **RAM:** 8GB mínimo, 16GB recomendado
- **Disco:** 50GB de espacio libre
- **CPU:** 4 núcleos o superior
- **Sistema Operativo:** Windows 10/11, Linux (Ubuntu 20.04+), macOS 12+

### Software Requerido
- **Docker** (opcional): Versión 20.10+ con Docker Compose
- **Git:** Para clonar el repositorio

---

## 🚀 Instalación Rápida

### Opción 1: Docker Compose (Recomendado)

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/ztna-modular.git
cd ztna-modular

# 2. Configurar variables de entorno
cp env.example .env
# Editar .env con tus configuraciones

# 3. Iniciar todos los servicios
docker-compose -f docker-compose.completo.yml up -d

# 4. Verificar que todos los servicios estén corriendo
python scripts/check_services.py
```

### Opción 2: Instalación Manual

Ver [INSTALL.md](INSTALL.md) para instrucciones detalladas de instalación manual.

---

## 💻 Uso

### Verificar Estado del Sistema

```bash
python scripts/check_services.py
```

### Autenticación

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

### Acceso a Recursos Protegidos

```bash
# Acceder a recurso protegido
curl http://localhost:8000/protected/resource \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### Configurar MFA

```bash
# Configurar MFA para un usuario
curl -X POST http://localhost:8003/ \
  -H "Content-Type: application/json" \
  -d '{
    "action": "setup_mfa",
    "user_id": "user123"
  }'
```

Para más ejemplos y casos de uso, consulta [INSTALL.md](INSTALL.md).

---

## 📚 Documentación

### Documentación Principal
- **[INSTALL.md](INSTALL.md)** - Guía completa de instalación y configuración
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Documentación de arquitectura del sistema
- **[API.md](API.md)** - Documentación de APIs y endpoints
- **[SECURITY.md](SECURITY.md)** - Guía de seguridad y mejores prácticas

### Documentación Técnica
- `Documentación/` - Documentación técnica detallada
- `scripts/` - Scripts de utilidad y automatización

---

## 🔐 Seguridad

### Características de Seguridad Implementadas

- ✅ **Rate Limiting** - Protección contra fuerza bruta
- ✅ **JWT Validation** - Validación estricta de tokens
- ✅ **SQL Injection Protection** - Uso de parámetros preparados
- ✅ **XSS Protection** - Headers de seguridad y sanitización
- ✅ **CSRF Protection** - Tokens y validaciones
- ✅ **MFA** - Autenticación de dos factores
- ✅ **TLS/SSL** - Cifrado en tránsito
- ✅ **Password Hashing** - bcrypt para almacenamiento seguro
- ✅ **Session Security** - Gestión segura de sesiones

### Pruebas de Seguridad

El proyecto incluye scripts de penetration testing que verifican la protección contra:
- Brute Force, SQL Injection, XSS
- Command Injection, Path Traversal
- Session Hijacking, Privilege Escalation
- DoS, Race Conditions, CSRF
- Y 30+ vectores de ataque adicionales

```bash
# Ejecutar pruebas de penetración
python scripts/pentest_ztna.py
python scripts/pentest_ztna_avanzado.py
```

---

## 🧪 Testing

### Pruebas de Funcionalidad

```bash
# Pruebas con entradas válidas
python scripts/test_sistema_valido.py

# Pruebas de penetración
python scripts/pentest_ztna.py
python scripts/pentest_ztna_avanzado.py
```

### Verificación de Servicios

```bash
# Health check de todos los servicios
python scripts/check_services.py
```

---

## 📊 Monitoreo

### Prometheus

Las métricas están disponibles en:
- Policy Engine: `http://localhost:9091/metrics`
- Risk Evaluator: `http://localhost:9092/metrics`
- IdP Connector: `http://localhost:9093/metrics`
- Edge Gateway: `http://localhost:8000/metrics`

### Grafana

Accede al dashboard de Grafana en `http://localhost:3000`
- Usuario: `admin`
- Contraseña: `admin123`

---

## 🏢 Características SaaS

- ✅ **Multi-Tenant** - Aislamiento completo de datos
- ✅ **Escalabilidad** - Arquitectura horizontalmente escalable
- ✅ **APIs Dinámicas** - Gestión programática de políticas
- ✅ **Auditoría** - Registro completo de eventos
- ✅ **Métricas** - Observabilidad completa del sistema

---

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor:

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

### Guías de Contribución

- Sigue las convenciones de código existentes
- Agrega tests para nuevas funcionalidades
- Actualiza la documentación según sea necesario
- Asegúrate de que todos los tests pasen

---

## 📝 Licencia

Este proyecto está licenciado bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para más detalles.

---

## 👥 Autores

**Fábrica 4.0**

- Desarrollo del sistema ZTNA Modular
- Implementación de arquitectura Zero Trust
- Integración de Machine Learning para detección de amenazas

---

## 🙏 Agradecimientos

- Comunidad de seguridad Zero Trust
- Contribuidores de proyectos open source utilizados
- Estándares NIST Zero Trust Framework

---

## 📞 Soporte

Para soporte, por favor:
- Abre un [Issue](https://github.com/tu-usuario/ztna-modular/issues) en GitHub
- Consulta la [documentación](INSTALL.md)
- Revisa las [preguntas frecuentes](FAQ.md)

---

## 🗺️ Roadmap

### Próximas Características
- [ ] Integración con proveedores IdP externos (Azure AD, Okta)
- [ ] SDKs para múltiples lenguajes
- [ ] Interfaz web mejorada
- [ ] Soporte para más protocolos (SAML, LDAP)
- [ ] Certificaciones de seguridad (SOC 2, ISO 27001)

---

## ⭐ Estado del Proyecto

**Versión:** 2.0.0  
**Estado:** ✅ **Producción Ready**  
**Puntuación ZTNA SaaS:** 100/100

---

**Última actualización:** 2025-12-04
