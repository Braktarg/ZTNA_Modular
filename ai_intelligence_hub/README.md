# 🤖 AI Intelligence Hub

**Sistema Centralizado de Inteligencia Artificial para ZTNA**

## 🚀 Inicio Rápido

### 1. Configurar API Key

```bash
# Obtén tu API key en: https://platform.openai.com/api-keys
export OPENAI_API_KEY="sk-proj-TU_API_KEY_AQUI"
```

### 2. Instalar Dependencias

```bash
pip install openai==1.12.0
```

### 3. Ejecutar el Servicio

```bash
# Opción 1: Python directo
python -m ai_intelligence_hub.main

# Opción 2: Docker Compose
docker-compose up -d ai-intelligence-hub

# Opción 3: Docker manual
docker build -t ztna-ai-hub -f docker/ai-intelligence-hub.Dockerfile .
docker run -d -p 8005:8005 \
  -e OPENAI_API_KEY="sk-proj-..." \
  ztna-ai-hub
```

### 4. Verificar Funcionamiento

```bash
# Health check
curl http://localhost:8005/health

# Pruebas completas
python scripts/test_ai_hub.py
```

## 🎯 ¿Qué hace?

El AI Intelligence Hub integra **3 módulos de seguridad** usando una sola API de OpenAI:

### 1️⃣ **Evaluación de Riesgo con IA**
- Calcula scores de riesgo (0-100) considerando contexto completo
- Analiza patrones temporales, geográficos, comportamentales
- Identifica factores de riesgo específicos

### 2️⃣ **Detección de Anomalías**
- Detecta desviaciones del comportamiento normal del usuario
- Identifica accesos sospechosos automáticamente
- Aprende el "baseline" de cada usuario

### 3️⃣ **Políticas Adaptativas**
- Decisiones de acceso inteligentes (ALLOW/DENY/CONDITIONS)
- Controles adaptativos según el riesgo
- Explicaciones en lenguaje natural

## 📊 Ejemplo de Uso

```bash
curl -X POST http://localhost:8005/ \
  -H "Content-Type: application/json" \
  -d '{
    "action": "evaluate",
    "user_id": "admin-001",
    "username": "admin",
    "groups": ["administracion"],
    "resource": "/archivos-compartidos/administracion/politicas.txt",
    "client_ip": "192.168.1.100",
    "device_info": {"type": "laptop", "os": "Windows 11"},
    "timestamp": "2025-08-28T14:00:00Z",
    "action_type": "READ"
  }'
```

**Respuesta:**
```json
{
  "allowed": true,
  "decision": "ALLOW",
  "risk_evaluation": {
    "risk_score": 15.0,
    "risk_level": "LOW"
  },
  "anomaly_detection": {
    "anomaly_detected": false
  },
  "adaptive_policy": {
    "required_controls": ["standard_access"],
    "session_duration_minutes": 480,
    "monitoring_level": "STANDARD"
  },
  "explanation": "Acceso permitido. Usuario autorizado, horario laboral, sin anomalías detectadas."
}
```

## 💰 Costos

### Por Evaluación

| Modelo | Costo/Evaluación | Precisión | Velocidad |
|--------|------------------|-----------|-----------|
| **GPT-4 Turbo** | ~$0.020 | Excelente | 2-3s |
| **GPT-3.5 Turbo** | ~$0.001 | Buena | 1-2s |

### Estimación Mensual

**Ejemplo:** 1000 usuarios, 10 accesos/día

- **GPT-4 Turbo**: $6,000/mes
- **GPT-3.5 Turbo**: $300/mes

### Optimizaciones Disponibles

- ✅ **Caché**: Ahorra ~40% usando decisiones similares recientes
- ✅ **Evaluación Selectiva**: Solo IA para casos complejos
- ✅ **Modelo Híbrido**: GPT-3.5 para bajo riesgo, GPT-4 para alto riesgo

## 🔒 Seguridad

### API Key

```bash
# ❌ NUNCA hardcodear
api_key = "sk-proj-ABC..."

# ✅ SIEMPRE usar variable de entorno
api_key = os.getenv('OPENAI_API_KEY')

# ✅ O usar secretos de Docker
docker secret create openai_key ./api_key.txt
```

### Protección de Datos

- 🔐 Datos en tránsito: HTTPS/TLS 1.3
- 🔐 Datos en reposo: Base de datos encriptada
- 🔐 Retención: Solo lo necesario, anonimización cuando sea posible

### Rate Limiting

- 60 requests/minuto
- 1000 requests/hora
- Fallback a reglas básicas si se excede

## 📚 Documentación Completa

Ver: `docs/AI_Intelligence_Hub_Documentation.md`

Incluye:
- Arquitectura detallada
- Integración con OpenAI
- Ejemplos completos
- Cumplimiento AI-RMF
- Optimización de costos

## 🧪 Pruebas

```bash
# Ejecutar suite completa de pruebas
python scripts/test_ai_hub.py

# Pruebas incluyen:
# - Health check
# - 4 escenarios de evaluación
# - Análisis de perfiles de usuario
# - Detección de amenazas
# - Estadísticas del sistema
```

## 🐛 Troubleshooting

### Error: "OPENAI_API_KEY no está configurada"

```bash
# Solución: Configurar variable de entorno
export OPENAI_API_KEY="sk-proj-..."

# O en Docker
docker run -e OPENAI_API_KEY="sk-proj-..." ...
```

### Error: "Rate limit exceeded"

Causas:
- Demasiadas solicitudes en poco tiempo
- Límite de cuenta OpenAI alcanzado

Solución:
- Esperar 1 minuto
- Aumentar límites en OpenAI dashboard
- Habilitar caché para reducir llamadas

### Error: "Invalid API key"

Causas:
- API key incorrecta
- API key revocada

Solución:
- Verificar la key en https://platform.openai.com/api-keys
- Generar nueva key si es necesario

## 📈 Métricas y Monitoreo

```bash
# Ver estadísticas
curl http://localhost:8005/stats

# Respuesta:
{
  "total_decisions": 1523,
  "total_events": 1523,
  "total_anomalies": 47,
  "anomaly_rate": "3.09%"
}
```

## 🔄 Actualización

```bash
# Reconstruir imagen
docker-compose build --no-cache ai-intelligence-hub

# Reiniciar servicio
docker-compose restart ai-intelligence-hub

# Verificar logs
docker-compose logs -f ai-intelligence-hub
```

## 🤝 Contribuir

Para mejorar el AI Hub:

1. Fork el repositorio
2. Crea una rama para tu feature
3. Realiza tus cambios
4. Ejecuta las pruebas
5. Crea un Pull Request

## 📞 Soporte

- **Documentación**: `docs/AI_Intelligence_Hub_Documentation.md`
- **Email**: support@fabrica40.com
- **Issues**: GitHub Issues

## 📝 Licencia

Desarrollado por **Fábrica 4.0**  
Versión: 1.0.0

---

**⚠️ RECORDATORIO:** Regenera tu OpenAI API key inmediatamente en https://platform.openai.com/api-keys

