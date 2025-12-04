#!/usr/bin/env python3
"""
AI Intelligence Hub - Sistema centralizado de IA para ZTNA
Utiliza OpenAI GPT-4 para evaluación de riesgo, detección de anomalías y políticas adaptativas
"""

import json
import logging
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import hashlib

# OpenAI
from openai import OpenAI

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AIIntelligenceHub:
    """
    Hub central de inteligencia artificial para ZTNA
    Integra 3 módulos usando OpenAI:
    1. Risk Evaluator AI
    2. Anomaly Detector
    3. Adaptive Policy Engine
    """
    
    def __init__(self, api_key: str, use_svm: bool = False):
        """Inicializa el hub de IA"""
        self.client = OpenAI(api_key=api_key)
        self.db_path = "data/databases/ai_hub.db"
        self.model = "gpt-4-turbo-preview"  # o "gpt-3.5-turbo" para costos más bajos
        
        # Inicializar base de datos
        self._init_database()
        
        # Cache de contextos
        self.user_contexts = {}
        self.anomaly_baselines = {}
        self.policy_cache = {}
        
        # Inicializar SVM Threat Classifier (opcional)
        self.use_svm = use_svm
        self.svm_threat_classifier = None
        if use_svm:
            try:
                from .svm_threat_classifier import SVMThreatClassifier
                self.svm_threat_classifier = SVMThreatClassifier()
                logger.info("SVM Threat Classifier inicializado en AI Hub")
            except Exception as e:
                logger.warning(f"No se pudo inicializar SVM Threat Classifier: {e}")
                self.use_svm = False
        
        logger.info("AI Intelligence Hub inicializado correctamente")
    
    def _init_database(self):
        """Inicializa la base de datos para almacenar contexto histórico"""
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Tabla de eventos históricos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS historical_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    resource TEXT,
                    client_ip TEXT,
                    risk_score REAL,
                    anomaly_detected INTEGER,
                    action_taken TEXT,
                    context TEXT
                )
            ''')
            
            # Tabla de perfiles de usuario (baseline)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_baselines (
                    user_id TEXT PRIMARY KEY,
                    typical_hours TEXT,
                    typical_locations TEXT,
                    typical_resources TEXT,
                    typical_devices TEXT,
                    access_frequency REAL,
                    last_updated TEXT
                )
            ''')
            
            # Tabla de decisiones de IA (para aprendizaje)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ai_decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    decision_type TEXT NOT NULL,
                    input_context TEXT,
                    ai_response TEXT,
                    confidence_score REAL,
                    feedback TEXT,
                    was_correct INTEGER
                )
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info("Base de datos AI Hub inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def comprehensive_evaluation(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluación comprehensiva que integra los 3 módulos simultáneamente
        
        Args:
            request_data: {
                'user_id': str,
                'username': str,
                'groups': List[str],
                'resource': str,
                'client_ip': str,
                'device_info': Dict,
                'timestamp': str,
                'action': str
            }
        
        Returns:
            {
                'allowed': bool,
                'risk_score': float,
                'anomaly_detected': bool,
                'policy_decision': Dict,
                'explanation': str,
                'recommended_controls': List[str]
            }
        """
        try:
            # 0. Pre-filtrado con SVM (si está habilitado y entrenado)
            threat_type = 'UNKNOWN'
            threat_confidence = 0.0
            
            if self.use_svm and self.svm_threat_classifier and self.svm_threat_classifier.is_trained:
                try:
                    threat_features = self.svm_threat_classifier.extract_threat_features(request_data)
                    threat_result = self.svm_threat_classifier.predict_threat_type(threat_features)
                    threat_type = threat_result.get('threat_type', 'UNKNOWN')
                    threat_confidence = threat_result.get('confidence', 0.0)
                    
                    # Si detecta amenaza con alta confianza, puede acelerar la decisión
                    if threat_type != 'NONE' and threat_confidence > 0.8:
                        logger.info(f"SVM detectó amenaza {threat_type} con confianza {threat_confidence:.2f}")
                except Exception as e:
                    logger.warning(f"Error en clasificación SVM de amenazas: {e}")
            
            # 1. Obtener contexto histórico del usuario
            user_context = self._get_user_context(request_data['user_id'])
            
            # 2. Construir el prompt comprehensivo para OpenAI (incluir info de SVM si disponible)
            prompt = self._build_comprehensive_prompt(request_data, user_context, threat_type=threat_type)
            
            # 3. Llamar a OpenAI con function calling
            response = self._call_openai_with_functions(prompt, request_data)
            
            # 4. Procesar y estructurar la respuesta
            result = self._process_ai_response(response, request_data)
            
            # Agregar información de SVM al resultado
            if threat_type != 'UNKNOWN':
                result['svm_threat_classification'] = {
                    'threat_type': threat_type,
                    'confidence': threat_confidence
                }
            
            # 5. Almacenar decisión para aprendizaje futuro
            self._store_decision(request_data, result)
            
            # 6. Actualizar baseline del usuario
            self._update_user_baseline(request_data)
            
            return result
            
        except Exception as e:
            logger.error(f"Error en evaluación comprehensiva: {e}")
            # Fallback a modo seguro
            return {
                'allowed': False,
                'risk_score': 100,
                'anomaly_detected': True,
                'policy_decision': {'action': 'DENY'},
                'explanation': f'Error en evaluación de IA: {str(e)}',
                'recommended_controls': ['manual_review']
            }
    
    def _get_user_context(self, user_id: str) -> Dict[str, Any]:
        """Obtiene el contexto histórico del usuario"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Obtener baseline del usuario
            cursor.execute('''
                SELECT * FROM user_baselines WHERE user_id = ?
            ''', (user_id,))
            
            baseline = cursor.fetchone()
            
            # Obtener últimos 50 eventos del usuario
            cursor.execute('''
                SELECT timestamp, event_type, resource, client_ip, risk_score, anomaly_detected
                FROM historical_events
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT 50
            ''', (user_id,))
            
            recent_events = cursor.fetchall()
            
            conn.close()
            
            return {
                'baseline': baseline,
                'recent_events': recent_events,
                'total_events': len(recent_events)
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo contexto de usuario: {e}")
            return {'baseline': None, 'recent_events': [], 'total_events': 0}
    
    def _build_comprehensive_prompt(self, request_data: Dict[str, Any], user_context: Dict[str, Any], threat_type: str = 'UNKNOWN') -> str:
        """Construye un prompt comprehensivo para OpenAI"""
        
        current_time = datetime.now(timezone.utc)
        hour_of_day = current_time.hour
        day_of_week = current_time.strftime('%A')
        
        # Agregar información de clasificación SVM si está disponible
        svm_info = ""
        if threat_type != 'UNKNOWN':
            svm_info = f"\n**⚠️ CLASIFICACIÓN PREVIA (SVM):**\n- Tipo de amenaza detectado: {threat_type}\n- Esta información puede ayudar a enfocar tu análisis.\n"
        
        prompt = f"""Eres un sistema de seguridad Zero Trust Network Access (ZTNA) avanzado con capacidades de IA.
{svm_info}
Tu tarea es analizar una solicitud de acceso y proporcionar una evaluación comprehensiva integrando:
Tu tarea es analizar una solicitud de acceso y proporcionar una evaluación comprehensiva integrando:

1. **EVALUACIÓN DE RIESGO**: Calcular un score de riesgo (0-100)
2. **DETECCIÓN DE ANOMALÍAS**: Identificar comportamientos anómalos
3. **DECISIÓN DE POLÍTICA ADAPTATIVA**: Determinar si permitir/denegar y qué controles aplicar

## CONTEXTO DE LA SOLICITUD:

**Usuario:**
- ID: {request_data.get('user_id')}
- Username: {request_data.get('username')}
- Grupos: {', '.join(request_data.get('groups', []))}

**Recurso Solicitado:**
- Path: {request_data.get('resource')}
- Acción: {request_data.get('action', 'READ')}

**Contexto de Acceso:**
- IP Cliente: {request_data.get('client_ip')}
- Dispositivo: {json.dumps(request_data.get('device_info', {}))}
- Hora: {hour_of_day}:00 hrs ({day_of_week})
- Timestamp: {current_time.isoformat()}

## CONTEXTO HISTÓRICO DEL USUARIO:

**Baseline del Usuario:**
{self._format_baseline(user_context.get('baseline'))}

**Eventos Recientes (últimos {user_context['total_events']} accesos):**
{self._format_recent_events(user_context.get('recent_events', []))}

## TU ANÁLISIS DEBE INCLUIR:

### 1. EVALUACIÓN DE RIESGO (0-100):
Considera:
- Hora de acceso (horario laboral vs fuera de horario)
- Ubicación (IP conocida vs desconocida)
- Recurso sensibilidad (público, interno, confidencial, secreto)
- Historial del usuario (comportamiento típico)
- Dispositivo (confiable vs desconocido)

### 2. DETECCIÓN DE ANOMALÍAS:
Identifica desviaciones de:
- Patrón temporal (horarios inusuales)
- Patrón geográfico (ubicaciones nuevas)
- Patrón de recursos (acceso a datos fuera de su área)
- Patrón de volumen (accesos masivos)

### 3. DECISIÓN DE POLÍTICA ADAPTATIVA:
Determina:
- ALLOW o DENY
- Controles adicionales necesarios (MFA, aprobación, monitoreo, restricciones)
- Duración de sesión apropiada
- Nivel de monitoreo requerido

## CLASIFICACIÓN DE RECURSOS:
- /archivos-compartidos/contabilidad/** → CONFIDENCIAL (requiere grupo: contabilidad)
- /archivos-compartidos/recursos-humanos/** → CONFIDENCIAL (requiere grupo: rrhh)
- /archivos-compartidos/proyectos/** → INTERNO (requiere grupo: proyectos)
- /archivos-compartidos/administracion/** → SECRETO (requiere grupo: administracion)

Proporciona tu análisis en formato JSON estructurado."""

        return prompt
    
    def _format_baseline(self, baseline) -> str:
        """Formatea el baseline del usuario para el prompt"""
        if not baseline:
            return "No hay baseline disponible (usuario nuevo o datos insuficientes)"
        
        return f"""
- Horarios típicos: {baseline[1]}
- Ubicaciones típicas: {baseline[2]}
- Recursos típicos: {baseline[3]}
- Dispositivos típicos: {baseline[4]}
- Frecuencia de acceso: {baseline[5]} accesos/día
- Última actualización: {baseline[6]}
"""
    
    def _format_recent_events(self, events: List) -> str:
        """Formatea eventos recientes para el prompt"""
        if not events:
            return "No hay eventos recientes registrados"
        
        formatted = []
        for event in events[:10]:  # Solo los últimos 10 para no saturar el prompt
            timestamp, event_type, resource, client_ip, risk_score, anomaly = event
            anomaly_flag = "🚨 ANOMALÍA" if anomaly else "✓ Normal"
            formatted.append(
                f"- {timestamp}: {event_type} → {resource} desde {client_ip} "
                f"(Riesgo: {risk_score:.1f}) {anomaly_flag}"
            )
        
        return "\n".join(formatted)
    
    def _call_openai_with_functions(self, prompt: str, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Llama a OpenAI con function calling para respuestas estructuradas"""
        
        functions = [
            {
                "name": "ztna_security_evaluation",
                "description": "Evalúa una solicitud de acceso ZTNA considerando riesgo, anomalías y políticas",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "risk_score": {
                            "type": "number",
                            "description": "Score de riesgo de 0 a 100 (0=sin riesgo, 100=máximo riesgo)"
                        },
                        "risk_level": {
                            "type": "string",
                            "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                            "description": "Nivel de riesgo categorizado"
                        },
                        "risk_factors": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Lista de factores que contribuyen al riesgo"
                        },
                        "anomaly_detected": {
                            "type": "boolean",
                            "description": "Si se detectó alguna anomalía en el comportamiento"
                        },
                        "anomaly_types": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Tipos de anomalías detectadas (temporal, geográfica, comportamental, etc.)"
                        },
                        "anomaly_severity": {
                            "type": "string",
                            "enum": ["NONE", "LOW", "MEDIUM", "HIGH"],
                            "description": "Severidad de las anomalías detectadas"
                        },
                        "policy_decision": {
                            "type": "string",
                            "enum": ["ALLOW", "DENY", "ALLOW_WITH_CONDITIONS"],
                            "description": "Decisión de política de acceso"
                        },
                        "required_controls": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Controles de seguridad requeridos (ej: MFA, aprobación, monitoreo)"
                        },
                        "session_duration_minutes": {
                            "type": "integer",
                            "description": "Duración máxima de sesión recomendada en minutos"
                        },
                        "monitoring_level": {
                            "type": "string",
                            "enum": ["STANDARD", "ENHANCED", "MAXIMUM"],
                            "description": "Nivel de monitoreo requerido para esta sesión"
                        },
                        "confidence_score": {
                            "type": "number",
                            "description": "Nivel de confianza en esta evaluación (0-1)"
                        },
                        "explanation": {
                            "type": "string",
                            "description": "Explicación detallada de la decisión para el usuario"
                        },
                        "security_recommendations": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Recomendaciones de seguridad adicionales"
                        }
                    },
                    "required": [
                        "risk_score", "risk_level", "anomaly_detected", 
                        "policy_decision", "confidence_score", "explanation"
                    ]
                }
            }
        ]
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "Eres un experto en seguridad cibernética y sistemas Zero Trust. "
                                   "Analizas solicitudes de acceso considerando múltiples dimensiones de riesgo "
                                   "y proporcionas decisiones fundamentadas y explicables."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                functions=functions,
                function_call={"name": "ztna_security_evaluation"},
                temperature=0.3,  # Bajo para decisiones más consistentes
                max_tokens=1500
            )
            
            # Extraer la respuesta de la función
            function_response = response.choices[0].message.function_call.arguments
            result = json.loads(function_response)
            
            logger.info(f"Evaluación AI completada - Decisión: {result.get('policy_decision')}, "
                       f"Riesgo: {result.get('risk_score')}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error llamando a OpenAI: {e}")
            raise
    
    def _process_ai_response(self, ai_response: Dict[str, Any], request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Procesa la respuesta de OpenAI y la estructura para ZTNA"""
        
        # Mapear decisión de política a booleano
        allowed = ai_response.get('policy_decision') in ['ALLOW', 'ALLOW_WITH_CONDITIONS']
        
        result = {
            # Decisión principal
            'allowed': allowed,
            'decision': ai_response.get('policy_decision', 'DENY'),
            
            # Módulo 1: Evaluación de Riesgo
            'risk_evaluation': {
                'risk_score': ai_response.get('risk_score', 100),
                'risk_level': ai_response.get('risk_level', 'CRITICAL'),
                'risk_factors': ai_response.get('risk_factors', [])
            },
            
            # Módulo 2: Detección de Anomalías
            'anomaly_detection': {
                'anomaly_detected': ai_response.get('anomaly_detected', False),
                'anomaly_types': ai_response.get('anomaly_types', []),
                'anomaly_severity': ai_response.get('anomaly_severity', 'NONE')
            },
            
            # Módulo 3: Política Adaptativa
            'adaptive_policy': {
                'required_controls': ai_response.get('required_controls', []),
                'session_duration_minutes': ai_response.get('session_duration_minutes', 30),
                'monitoring_level': ai_response.get('monitoring_level', 'STANDARD')
            },
            
            # Metadatos
            'confidence_score': ai_response.get('confidence_score', 0.5),
            'explanation': ai_response.get('explanation', 'Evaluación de IA completada'),
            'security_recommendations': ai_response.get('security_recommendations', []),
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'ai_model': self.model
        }
        
        return result
    
    def _store_decision(self, request_data: Dict[str, Any], result: Dict[str, Any]):
        """Almacena la decisión de IA para aprendizaje futuro"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO ai_decisions 
                (timestamp, decision_type, input_context, ai_response, confidence_score)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                datetime.now(timezone.utc).isoformat(),
                'comprehensive_evaluation',
                json.dumps(request_data),
                json.dumps(result),
                result.get('confidence_score', 0.5)
            ))
            
            # Almacenar en eventos históricos
            cursor.execute('''
                INSERT INTO historical_events
                (timestamp, user_id, event_type, resource, client_ip, risk_score, anomaly_detected, action_taken, context)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now(timezone.utc).isoformat(),
                request_data.get('user_id'),
                'access_request',
                request_data.get('resource'),
                request_data.get('client_ip'),
                result['risk_evaluation']['risk_score'],
                1 if result['anomaly_detection']['anomaly_detected'] else 0,
                result.get('decision'),
                json.dumps(request_data)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error almacenando decisión: {e}")
    
    def _update_user_baseline(self, request_data: Dict[str, Any]):
        """Actualiza el baseline del usuario basándose en nuevos accesos"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            user_id = request_data.get('user_id')
            
            # Calcular estadísticas de los últimos 30 días
            cursor.execute('''
                SELECT 
                    GROUP_CONCAT(DISTINCT CAST(strftime('%H', timestamp) AS INTEGER)),
                    GROUP_CONCAT(DISTINCT client_ip),
                    GROUP_CONCAT(DISTINCT resource),
                    COUNT(*) as total_accesses
                FROM historical_events
                WHERE user_id = ?
                AND datetime(timestamp) > datetime('now', '-30 days')
            ''', (user_id,))
            
            stats = cursor.fetchone()
            
            if stats and stats[3] > 0:  # Si hay datos suficientes
                typical_hours = stats[0] or "No data"
                typical_locations = stats[1] or "No data"
                typical_resources = stats[2] or "No data"
                access_frequency = stats[3] / 30.0  # Promedio diario
                
                # Actualizar o insertar baseline
                cursor.execute('''
                    INSERT OR REPLACE INTO user_baselines
                    (user_id, typical_hours, typical_locations, typical_resources, 
                     typical_devices, access_frequency, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user_id,
                    typical_hours,
                    typical_locations,
                    typical_resources,
                    "N/A",  # Placeholder para dispositivos
                    access_frequency,
                    datetime.now(timezone.utc).isoformat()
                ))
                
                conn.commit()
            
            conn.close()
            
        except Exception as e:
            logger.error(f"Error actualizando baseline: {e}")
    
    def get_user_risk_profile(self, user_id: str) -> Dict[str, Any]:
        """Obtiene el perfil de riesgo completo de un usuario usando IA"""
        try:
            context = self._get_user_context(user_id)
            
            prompt = f"""Analiza el perfil de riesgo del usuario {user_id} basándote en su historial.

CONTEXTO:
{self._format_baseline(context.get('baseline'))}

EVENTOS RECIENTES:
{self._format_recent_events(context.get('recent_events', []))}

Proporciona:
1. Nivel de confianza general del usuario (0-100)
2. Patrones de comportamiento identificados
3. Riesgos potenciales
4. Recomendaciones de seguridad
"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un analista de seguridad experto."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5,
                max_tokens=800
            )
            
            analysis = response.choices[0].message.content
            
            return {
                'user_id': user_id,
                'analysis': analysis,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo perfil de riesgo: {e}")
            return {'error': str(e)}
    
    def detect_security_threats(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """Detecta amenazas de seguridad en el sistema usando análisis de IA"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Obtener eventos sospechosos recientes
            cursor.execute('''
                SELECT user_id, COUNT(*) as access_count, 
                       AVG(risk_score) as avg_risk,
                       SUM(anomaly_detected) as anomaly_count
                FROM historical_events
                WHERE datetime(timestamp) > datetime('now', '-' || ? || ' hours')
                GROUP BY user_id
                HAVING anomaly_count > 0 OR avg_risk > 50
                ORDER BY anomaly_count DESC, avg_risk DESC
                LIMIT 10
            ''', (time_window_hours,))
            
            suspicious_users = cursor.fetchall()
            conn.close()
            
            if not suspicious_users:
                return {
                    'threats_detected': False,
                    'message': 'No se detectaron amenazas significativas'
                }
            
            # Analizar con IA
            prompt = f"""Analiza los siguientes usuarios con actividad sospechosa en las últimas {time_window_hours} horas:

"""
            for user_id, access_count, avg_risk, anomaly_count in suspicious_users:
                prompt += f"- Usuario: {user_id}, Accesos: {access_count}, Riesgo promedio: {avg_risk:.1f}, Anomalías: {anomaly_count}\n"
            
            prompt += """
Identifica:
1. Patrones de ataque potenciales
2. Usuarios de mayor riesgo
3. Recomendaciones de acción inmediata
4. Nivel de criticidad general (LOW/MEDIUM/HIGH/CRITICAL)
"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un analista de seguridad de SOC (Security Operations Center)."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            threat_analysis = response.choices[0].message.content
            
            return {
                'threats_detected': True,
                'suspicious_users_count': len(suspicious_users),
                'analysis': threat_analysis,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error detectando amenazas: {e}")
            return {'error': str(e)}


class AIHubRequestHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el AI Intelligence Hub"""
    
    ai_hub: AIIntelligenceHub = None
    
    def log_message(self, format, *args):
        """Sobrescribe log_message para usar logger"""
        logger.info(f"{self.address_string()} - {format % args}")
    
    def do_POST(self):
        """Maneja requests POST"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            if not post_data:
                self.send_error(400, "No data provided")
                return
            
            request_data = json.loads(post_data.decode())
            action = request_data.get('action', '')
            
            if action == 'evaluate':
                response = self.ai_hub.comprehensive_evaluation(request_data)
            elif action == 'user_profile':
                response = self.ai_hub.get_user_risk_profile(request_data.get('user_id'))
            elif action == 'detect_threats':
                response = self.ai_hub.detect_security_threats(
                    request_data.get('time_window_hours', 24)
                )
            else:
                self.send_error(400, "Invalid action")
                return
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response, indent=2).encode())
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error en POST handler: {e}")
            self.send_error(500, "Internal Server Error")
    
    def do_GET(self):
        """Maneja requests GET"""
        if self.path == "/health":
            self._handle_health_check()
        elif self.path == "/stats":
            self._handle_stats()
        else:
            self.send_error(404, "Not Found")
    
    def _handle_health_check(self):
        """Endpoint de health check"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        health = {
            "status": "healthy",
            "service": "ai-intelligence-hub",
            "version": "1.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        self.wfile.write(json.dumps(health).encode())
    
    def _handle_stats(self):
        """Endpoint de estadísticas"""
        try:
            conn = sqlite3.connect(self.ai_hub.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM ai_decisions')
            total_decisions = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM historical_events')
            total_events = cursor.fetchone()[0]
            
            cursor.execute('''
                SELECT COUNT(*) FROM historical_events 
                WHERE anomaly_detected = 1
            ''')
            total_anomalies = cursor.fetchone()[0]
            
            conn.close()
            
            stats = {
                "total_decisions": total_decisions,
                "total_events": total_events,
                "total_anomalies": total_anomalies,
                "anomaly_rate": f"{(total_anomalies/total_events*100):.2f}%" if total_events > 0 else "0%"
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(stats, indent=2).encode())
            
        except Exception as e:
            logger.error(f"Error obteniendo stats: {e}")
            self.send_error(500, "Internal Server Error")


def main():
    """Función principal del AI Intelligence Hub"""
    try:
        # Obtener API key desde variable de entorno (MÁS SEGURO)
        api_key = os.getenv('OPENAI_API_KEY')
        
        # Si no está en variable de entorno, intentar desde archivo de configuración
        if not api_key:
            config_path = Path('config/ai_hub_config.json')
            if config_path.exists():
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)
                        api_key = config.get('openai_api_key', '').strip()
                        if api_key:
                            logger.info("API Key cargada desde archivo de configuración")
                except Exception as e:
                    logger.warning(f"Error leyendo archivo de configuración: {e}")
        
        if not api_key:
            logger.error("=" * 60)
            logger.error("OPENAI_API_KEY no está configurada")
            logger.error("=" * 60)
            logger.info("Opciones para configurar:")
            logger.info("  1. Variable de entorno: $env:OPENAI_API_KEY = 'sk-proj-...'")
            logger.info("  2. Archivo de configuración: config/ai_hub_config.json")
            logger.info("  3. Script automático: python scripts/setup_ai_hub.py")
            logger.info("")
            logger.info("Ver: Documentación/Configuracion_AI_Hub.md para más detalles")
            return
        
        # Inicializar hub de IA
        ai_hub = AIIntelligenceHub(api_key)
        AIHubRequestHandler.ai_hub = ai_hub
        
        # Configurar servidor HTTP
        host = "0.0.0.0"
        port = 8005
        
        server = HTTPServer((host, port), AIHubRequestHandler)
        
        logger.info(f"🤖 AI Intelligence Hub iniciado en {host}:{port}")
        logger.info(f"📊 Modelo: {ai_hub.model}")
        logger.info(f"✨ Integrando: Risk Evaluation + Anomaly Detection + Adaptive Policies")
        
        # Ejecutar servidor
        server.serve_forever()
        
    except KeyboardInterrupt:
        logger.info("AI Intelligence Hub detenido por el usuario")
    except Exception as e:
        logger.error(f"Error fatal en AI Intelligence Hub: {e}")
        raise


if __name__ == "__main__":
    main()

