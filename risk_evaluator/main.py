#!/usr/bin/env python3
"""
Risk Evaluator - Evaluador de Riesgo ZTNA
Evalúa nivel de riesgo en tiempo real para decisiones de acceso
"""

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import hashlib
import uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge
import ipaddress
import re

# Métricas de Prometheus
RISK_EVALUATIONS = Counter('ztna_risk_evaluations_total', 'Total risk evaluations', ['risk_level'])
RISK_SCORE_HISTOGRAM = Histogram('ztna_risk_score_distribution', 'Risk score distribution')
HIGH_RISK_ALERTS = Counter('ztna_high_risk_alerts_total', 'Total high risk alerts')
RISK_EVALUATION_TIME = Histogram('ztna_risk_evaluation_seconds', 'Risk evaluation time in seconds')
ACTIVE_RISK_SESSIONS = Gauge('ztna_active_risk_sessions', 'Number of active high risk sessions')

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RiskFactor:
    """Factor individual de riesgo"""
    
    def __init__(self, name: str, weight: float, description: str = ""):
        self.name = name
        self.weight = weight
        self.description = description
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """Calcula score para este factor de riesgo"""
        raise NotImplementedError("Subclases deben implementar calculate_score")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el factor a diccionario"""
        return {
            'name': self.name,
            'weight': self.weight,
            'description': self.description
        }

class LocationRiskFactor(RiskFactor):
    """MEJORA: Factor de riesgo basado en ubicación con detección VPN/Proxy y geolocalización"""
    
    def __init__(self):
        super().__init__("location", 0.25, "Riesgo basado en ubicación geográfica")
        
        # Países de alto riesgo (ejemplo)
        self.high_risk_countries = {'XX', 'YY', 'ZZ'}
        
        # MEJORA: Rangos de IP conocidos de VPN/Proxy
        self.vpn_proxy_ranges = [
            # Rangos comunes de VPN (ejemplos - en producción usar base de datos actualizada)
            ipaddress.IPv4Network('103.152.112.0/22'),  # Ejemplo VPN
            ipaddress.IPv4Network('185.220.100.0/22'),   # Ejemplo VPN
        ]
        
        # Redes de alto riesgo
        self.high_risk_networks = [
            ipaddress.IPv4Network('0.0.0.0/0'),  # Internet público
        ]
        
        # Redes seguras
        self.safe_networks = [
            ipaddress.IPv4Network('192.168.0.0/16'),  # Red interna
            ipaddress.IPv4Network('10.0.0.0/8'),      # Red corporativa
            ipaddress.IPv4Network('172.16.0.0/12'),   # Red corporativa
        ]
        
        # MEJORA: Cache de geolocalización
        self.geo_cache = {}
    
    def _detect_vpn_proxy(self, client_ip: str) -> Dict[str, Any]:
        """MEJORA: Detecta si la IP es de VPN/Proxy"""
        try:
            ip = ipaddress.IPv4Address(client_ip)
            
            # Verificar rangos conocidos de VPN/Proxy
            for vpn_range in self.vpn_proxy_ranges:
                if ip in vpn_range:
                    return {'is_vpn': True, 'is_proxy': False, 'confidence': 0.7}
            
            # MEJORA: Detección por headers (si están disponibles)
            # En producción, usar servicios como ipinfo.io, maxmind, etc.
            # Por ahora, detección básica por patrones de IP
            
            # IPs que terminan en ciertos rangos pueden ser proxies
            ip_parts = client_ip.split('.')
            if len(ip_parts) == 4:
                # Algunos proxies usan rangos específicos
                if ip_parts[0] in ['185', '103', '104']:
                    return {'is_vpn': False, 'is_proxy': True, 'confidence': 0.5}
            
            return {'is_vpn': False, 'is_proxy': False, 'confidence': 0.0}
        except:
            return {'is_vpn': False, 'is_proxy': False, 'confidence': 0.0}
    
    def _get_geolocation(self, client_ip: str) -> Dict[str, Any]:
        """MEJORA: Obtiene geolocalización básica por IP"""
        # Verificar cache
        if client_ip in self.geo_cache:
            return self.geo_cache[client_ip]
        
        # MEJORA: Geolocalización básica (en producción usar servicio real)
        # Por ahora, simulación básica basada en IP
        geo_data = {
            'country': 'UNKNOWN',
            'city': 'UNKNOWN',
            'latitude': 0.0,
            'longitude': 0.0
        }
        
        try:
            ip = ipaddress.IPv4Address(client_ip)
            
            # Simulación básica: IPs privadas = local
            if ip.is_private:
                geo_data = {
                    'country': 'LOCAL',
                    'city': 'LOCAL',
                    'latitude': 0.0,
                    'longitude': 0.0
                }
            else:
                # En producción, usar API de geolocalización (ipinfo.io, maxmind, etc.)
                # Por ahora, valores por defecto
                geo_data = {
                    'country': 'US',  # Por defecto
                    'city': 'Unknown',
                    'latitude': 0.0,
                    'longitude': 0.0
                }
            
            # Cachear resultado
            self.geo_cache[client_ip] = geo_data
            return geo_data
        except:
            return geo_data
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """MEJORA: Calcula score de riesgo de ubicación con VPN/Proxy y geolocalización"""
        client_ip = context.get('client_ip', '')
        country = context.get('country', '')
        
        if not client_ip:
            return 0.0
        
        try:
            ip = ipaddress.IPv4Address(client_ip)
            score = 0.0
            
            # Verificar si es red segura
            for network in self.safe_networks:
                if ip in network:
                    return 0.1  # Riesgo muy bajo para redes internas
            
            # MEJORA: Detectar VPN/Proxy
            vpn_proxy_info = self._detect_vpn_proxy(client_ip)
            if vpn_proxy_info.get('is_vpn', False):
                score += 0.3  # VPN aumenta riesgo
                logger.warning(f"VPN detectado para IP {client_ip}")
            if vpn_proxy_info.get('is_proxy', False):
                score += 0.2  # Proxy aumenta riesgo
                logger.warning(f"Proxy detectado para IP {client_ip}")
            
            # MEJORA: Obtener geolocalización si no está en contexto
            if not country:
                geo_data = self._get_geolocation(client_ip)
                country = geo_data.get('country', '')
                context['country'] = country
                context['city'] = geo_data.get('city', '')
            
            # Verificar país
            if country in self.high_risk_countries:
                score += 0.3  # País de alto riesgo
            
            # Verificar si es red de alto riesgo
            for network in self.high_risk_networks:
                if ip in network:
                    score += 0.2  # Internet público
            
            # IP pública no clasificada
            if score == 0.0:
                score = 0.6
            
            return min(score, 1.0)
            
        except ValueError:
            # IP inválida
            return 0.5

class DeviceRiskFactor(RiskFactor):
    """Factor de riesgo basado en dispositivo"""
    
    def __init__(self):
        super().__init__("device", 0.20, "Riesgo basado en características del dispositivo")
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """Calcula score de riesgo del dispositivo"""
        device_info = context.get('device_info', {})
        user_agent = context.get('user_agent', '')
        
        score = 0.0
        
        # Verificar EDR
        if not device_info.get('edr_active', False):
            score += 0.3
        
        # Verificar encriptación de disco
        if not device_info.get('disk_encrypted', False):
            score += 0.2
        
        # Verificar antivirus
        if not device_info.get('antivirus_updated', False):
            score += 0.2
        
        # Verificar nivel de parches
        patch_level = device_info.get('patch_level_days', 999)
        if patch_level > 30:
            score += 0.2
        elif patch_level > 7:
            score += 0.1
        
        # Verificar tipo de dispositivo
        if 'Mobile' in user_agent:
            score += 0.1  # Dispositivos móviles tienen riesgo adicional
        
        return min(score, 1.0)

class BehaviorRiskFactor(RiskFactor):
    """MEJORA: Factor de riesgo basado en comportamiento con detección de impossible travel"""
    
    def __init__(self, svm_anomaly_detector=None):
        super().__init__("behavior", 0.25, "Riesgo basado en comportamiento del usuario")
        self.svm_anomaly_detector = svm_anomaly_detector
        
        # MEJORA: Historial de ubicaciones por usuario para detectar impossible travel
        self.user_location_history = {}  # user_id -> [(timestamp, country, city, ip), ...]
    
    def _detect_impossible_travel(self, user_id: str, current_country: str, current_city: str, 
                                   current_ip: str, current_time: float) -> Dict[str, Any]:
        """MEJORA: Detecta viajes imposibles basados en geolocalización"""
        if user_id not in self.user_location_history:
            # Primera vez que vemos a este usuario
            self.user_location_history[user_id] = []
            return {'is_impossible': False, 'confidence': 0.0, 'reason': 'First access'}
        
        history = self.user_location_history[user_id]
        if not history:
            return {'is_impossible': False, 'confidence': 0.0, 'reason': 'No history'}
        
        # Obtener última ubicación conocida
        last_timestamp, last_country, last_city, last_ip = history[-1]
        time_diff_hours = (current_time - last_timestamp) / 3600
        
        # Si es la misma ubicación, no hay problema
        if current_country == last_country and current_city == last_city:
            return {'is_impossible': False, 'confidence': 0.0, 'reason': 'Same location'}
        
        # MEJORA: Calcular distancia mínima requerida (simplificado)
        # En producción, usar geopy o similar para calcular distancias reales
        # Por ahora, asumimos que cambiar de país en menos de 1 hora es sospechoso
        if current_country != last_country and time_diff_hours < 1.0:
            logger.warning(f"Impossible travel detectado: {last_country} -> {current_country} en {time_diff_hours:.2f} horas")
            return {
                'is_impossible': True,
                'confidence': 0.9,
                'reason': f'Country change in {time_diff_hours:.2f}h',
                'from': f'{last_country}/{last_city}',
                'to': f'{current_country}/{current_city}'
            }
        
        # Cambio de ciudad en muy poco tiempo también es sospechoso
        if current_city != last_city and time_diff_hours < 0.5:
            logger.warning(f"Rapid location change: {last_city} -> {current_city} en {time_diff_hours:.2f} horas")
            return {
                'is_impossible': True,
                'confidence': 0.7,
                'reason': f'City change in {time_diff_hours:.2f}h',
                'from': f'{last_country}/{last_city}',
                'to': f'{current_country}/{current_city}'
            }
        
        return {'is_impossible': False, 'confidence': 0.0, 'reason': 'Normal travel'}
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """MEJORA: Calcula score de riesgo de comportamiento con impossible travel"""
        score = 0.0
        user_id = context.get('user_id', '')
        client_ip = context.get('client_ip', '')
        country = context.get('country', '')
        city = context.get('city', '')
        
        # MEJORA: Detectar impossible travel
        if user_id and country:
            current_time = time.time()
            travel_check = self._detect_impossible_travel(user_id, country, city, client_ip, current_time)
            
            if travel_check.get('is_impossible', False):
                score += 0.5  # Impossible travel aumenta significativamente el riesgo
                logger.warning(f"Impossible travel detectado para {user_id}: {travel_check.get('reason', '')}")
            
            # Actualizar historial (mantener solo últimas 10 ubicaciones)
            if user_id not in self.user_location_history:
                self.user_location_history[user_id] = []
            self.user_location_history[user_id].append((current_time, country, city, client_ip))
            if len(self.user_location_history[user_id]) > 10:
                self.user_location_history[user_id].pop(0)
        
        # Verificar hora de acceso
        current_hour = datetime.now().hour
        if current_hour < 6 or current_hour > 22:
            score += 0.2  # Acceso fuera de horario laboral
        
        # Verificar frecuencia de acceso
        access_frequency = context.get('access_frequency', 1)
        if access_frequency > 100:  # Más de 100 accesos por hora
            score += 0.3
        
        # Verificar cambios de ubicación
        location_changes = context.get('location_changes', 0)
        if location_changes > 3:  # Más de 3 cambios de ubicación en sesión
            score += 0.3
        
        # Detección de anomalías con SVM (si está disponible)
        if self.svm_anomaly_detector and self.svm_anomaly_detector.is_trained:
            try:
                anomaly_score = self.svm_anomaly_detector.detect_anomaly(context)
                if anomaly_score > 0.7:
                    score += 0.3
            except Exception as e:
                logger.warning(f"Error en detección SVM: {e}")
        
        return min(score, 1.0)

class UserRiskFactor(RiskFactor):
    """Factor de riesgo basado en usuario"""
    
    def __init__(self):
        super().__init__("user", 0.15, "Riesgo basado en perfil del usuario")
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """Calcula score de riesgo del usuario"""
        score = 0.0
        
        # Verificar nivel de privilegio
        user_roles = context.get('user_roles', [])
        if 'admin' in user_roles or 'root' in user_roles:
            score += 0.3  # Usuarios privilegiados tienen riesgo adicional
        
        # Verificar historial de incidentes
        incident_count = context.get('incident_count', 0)
        if incident_count > 5:
            score += 0.4
        elif incident_count > 2:
            score += 0.2
        
        # Verificar antigüedad de la cuenta
        account_age_days = context.get('account_age_days', 0)
        if account_age_days < 30:
            score += 0.2  # Cuentas nuevas tienen riesgo adicional
        
        # Verificar MFA
        if not context.get('mfa_enabled', False):
            score += 0.2
        
        return min(score, 1.0)

class ResourceRiskFactor(RiskFactor):
    """Factor de riesgo basado en recurso"""
    
    def __init__(self):
        super().__init__("resource", 0.15, "Riesgo basado en sensibilidad del recurso")
    
    def calculate_score(self, context: Dict[str, Any]) -> float:
        """Calcula score de riesgo del recurso"""
        score = 0.0
        
        # Verificar sensibilidad del recurso
        resource_sensitivity = context.get('resource_sensitivity', 'LOW')
        if resource_sensitivity == 'CRITICAL':
            score += 0.5
        elif resource_sensitivity == 'HIGH':
            score += 0.3
        elif resource_sensitivity == 'MEDIUM':
            score += 0.2
        
        # Verificar tipo de recurso
        resource_type = context.get('resource_type', '')
        if resource_type in ['database', 'admin_panel', 'financial_data']:
            score += 0.3
        
        # Verificar accesos previos
        previous_access_count = context.get('previous_access_count', 0)
        if previous_access_count == 0:
            score += 0.2  # Primer acceso al recurso
        
        return min(score, 1.0)

class RiskEvaluator:
    """Evaluador principal de riesgo"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Inicializar SVM primero (si está habilitado)
        self.svm_risk_classifier = None
        self.svm_anomaly_detector = None
        self.use_svm = config.get('use_svm', False)
        
        if self.use_svm:
            try:
                from .svm_risk_classifier import SVMRiskClassifier
                from .svm_anomaly_detector import SVMAnomalyDetector
                self.svm_risk_classifier = SVMRiskClassifier()
                self.svm_anomaly_detector = SVMAnomalyDetector()
                logger.info("SVM Risk Classifier y Anomaly Detector inicializados")
            except Exception as e:
                logger.warning(f"No se pudo inicializar SVM: {e}. Se usará solo sistema tradicional.")
                self.use_svm = False
        
        # Inicializar factores de riesgo
        self.risk_factors = [
            LocationRiskFactor(),
            DeviceRiskFactor(),
            BehaviorRiskFactor(svm_anomaly_detector=self.svm_anomaly_detector),
            UserRiskFactor(),
            ResourceRiskFactor()
        ]
        
        # Inicializar base de datos
        self._init_database()
        
        # Cache de evaluaciones
        self.evaluation_cache = {}
        self.cache_ttl = config.get('cache_ttl', 300)
        
        # Historial de evaluaciones
        self.evaluation_history = []
        self.max_history = 1000
        
        # Umbrales de riesgo
        self.risk_thresholds = {
            'LOW': 30,
            'MEDIUM': 60,
            'HIGH': 80,
            'CRITICAL': 90
        }
    
    def _init_database(self):
        """Inicializa base de datos SQLite"""
        try:
            self.db_conn = sqlite3.connect(
                self.config.get('db_path', 'data/risk_evaluator.db'),
                check_same_thread=False
            )
            cursor = self.db_conn.cursor()
            
            # Tabla de evaluaciones de riesgo (MEJORA: Multi-tenant)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS risk_evaluations (
                    id TEXT PRIMARY KEY,
                    tenant_id TEXT DEFAULT 'default',
                    session_id TEXT,
                    user_id TEXT,
                    client_ip TEXT,
                    risk_score REAL,
                    risk_level TEXT,
                    factors TEXT,
                    timestamp TEXT,
                    context TEXT
                )
            ''')
            
            # Tabla de factores de riesgo
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS risk_factors (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    weight REAL NOT NULL,
                    description TEXT,
                    created_at TEXT
                )
            ''')
            
            # Tabla de alertas de alto riesgo
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS high_risk_alerts (
                    id TEXT PRIMARY KEY,
                    evaluation_id TEXT,
                    risk_score REAL,
                    risk_level TEXT,
                    alert_message TEXT,
                    timestamp TEXT,
                    acknowledged BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (evaluation_id) REFERENCES risk_evaluations (id)
                )
            ''')
            
            self.db_conn.commit()
            logger.info("Base de datos del Risk Evaluator inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def evaluate_risk(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Evalúa el riesgo de un request"""
        start_time = time.time()
        
        try:
            # Generar ID de evaluación
            evaluation_id = str(uuid.uuid4())
            
            # Verificar cache
            cache_key = self._generate_cache_key(context)
            if cache_key in self.evaluation_cache:
                cached_result = self.evaluation_cache[cache_key]
                if time.time() - cached_result['timestamp'] < self.cache_ttl:
                    return cached_result['result']
            
            # Calcular score para cada factor
            factor_scores = {}
            total_score = 0.0
            total_weight = 0.0
            
            for factor in self.risk_factors:
                factor_score = factor.calculate_score(context)
                factor_scores[factor.name] = {
                    'score': factor_score,
                    'weight': factor.weight,
                    'description': factor.description
                }
                
                total_score += factor_score * factor.weight
                total_weight += factor.weight
            
            # Normalizar score final
            if total_weight > 0:
                final_score = (total_score / total_weight) * 100
            else:
                final_score = 0.0
            
            # Integración con SVM (si está habilitado y entrenado)
            svm_risk_level = None
            svm_confidence = 0.0
            anomaly_detected = False
            
            if self.use_svm and self.svm_risk_classifier and self.svm_risk_classifier.is_trained:
                try:
                    # Obtener predicción de SVM
                    svm_features = self.svm_risk_classifier.extract_features(context, factor_scores)
                    svm_result = self.svm_risk_classifier.predict_risk_level(svm_features)
                    
                    svm_risk_level = svm_result['risk_level']
                    svm_confidence = svm_result['confidence']
                    
                    # Combinar resultados: promedio ponderado por confianza
                    traditional_score = final_score
                    svm_score = self._risk_level_to_score(svm_risk_level)
                    
                    # Peso mayor a SVM si tiene alta confianza
                    svm_weight = svm_confidence * 0.5  # Máximo 50% de peso
                    traditional_weight = 1.0 - svm_weight
                    
                    final_score = (traditional_score * traditional_weight + 
                                  svm_score * svm_weight)
                    
                    logger.debug(f"SVM predijo: {svm_risk_level} (confianza: {svm_confidence:.2f}), "
                               f"Score combinado: {final_score:.2f}")
                except Exception as e:
                    logger.warning(f"Error en predicción SVM: {e}")
            
            # Detección de anomalías comportamentales
            if self.use_svm and self.svm_anomaly_detector:
                try:
                    user_id = context.get('user_id', '')
                    if user_id:
                        # Obtener historial del usuario
                        user_history = self._get_user_history(user_id, limit=100)
                        
                        # Extraer características comportamentales
                        behavior_features = self.svm_anomaly_detector.extract_behavior_features(
                            context, user_history
                        )
                        
                        # Detectar anomalía
                        anomaly_result = self.svm_anomaly_detector.detect_anomaly(
                            behavior_features, user_id
                        )
                        
                        if anomaly_result.get('is_anomaly', False):
                            anomaly_detected = True
                            # Aumentar score si hay anomalía
                            anomaly_confidence = anomaly_result.get('confidence', 0.0)
                            final_score += anomaly_confidence * 20.0  # Aumentar hasta 20 puntos
                            final_score = min(final_score, 100.0)
                            
                            logger.warning(f"Anomalía comportamental detectada para usuario {user_id}: "
                                         f"confianza {anomaly_confidence:.2f}")
                except Exception as e:
                    logger.warning(f"Error en detección de anomalías: {e}")
            
            # Determinar nivel de riesgo
            risk_level = self._determine_risk_level(final_score)
            
            # Crear resultado
            result = {
                'evaluation_id': evaluation_id,
                'risk_score': round(final_score, 2),
                'risk_level': risk_level,
                'factor_scores': factor_scores,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'recommendations': self._generate_recommendations(final_score, factor_scores),
                'svm_enabled': self.use_svm,
                'anomaly_detected': anomaly_detected
            }
            
            # Agregar información de SVM si está disponible
            if svm_risk_level:
                result['svm_prediction'] = {
                    'risk_level': svm_risk_level,
                    'confidence': round(svm_confidence, 3)
                }
            
            # Guardar en base de datos
            self._save_evaluation_to_db(evaluation_id, context, result)
            
            # Enviar evento al Audit Logger
            try:
                import requests
                audit_event = {
                    'event_type': 'RISK_EVALUATION',
                    'user_id': context.get('user_id', 'unknown'),
                    'client_ip': context.get('client_ip', ''),
                    'resource': context.get('resource', ''),
                    'severity': risk_level,
                    'description': f'Evaluación de riesgo: {risk_level} (Score: {final_score:.2f})',
                    'metadata': {
                        'evaluation_id': evaluation_id,
                        'risk_score': final_score,
                        'risk_level': risk_level,
                        'anomaly_detected': anomaly_detected
                    }
                }
                requests.post(
                    'http://localhost:8004',
                    json=audit_event,
                    timeout=0.5  # Timeout corto para no bloquear
                )
            except:
                pass  # No bloquear si el Audit Logger no está disponible
            
            # Verificar si es alerta de alto riesgo
            if risk_level in ['HIGH', 'CRITICAL']:
                self._create_high_risk_alert(evaluation_id, result)
                HIGH_RISK_ALERTS.inc()
            
            # Actualizar cache
            self.evaluation_cache[cache_key] = {
                'result': result,
                'timestamp': time.time()
            }
            
            # Actualizar historial
            self._update_history(result)
            
            # Registrar métricas
            duration = time.time() - start_time
            RISK_EVALUATION_TIME.observe(duration)
            RISK_EVALUATIONS.labels(risk_level=risk_level).inc()
            RISK_SCORE_HISTOGRAM.observe(final_score)
            
            # Actualizar métricas de sesiones activas de alto riesgo
            if risk_level in ['HIGH', 'CRITICAL']:
                ACTIVE_RISK_SESSIONS.inc()
            
            return result
            
        except Exception as e:
            logger.error(f"Error evaluando riesgo: {e}")
            return {
                'evaluation_id': str(uuid.uuid4()),
                'risk_score': 100,
                'risk_level': 'CRITICAL',
                'factor_scores': {},
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'error': str(e)
            }
    
    def _determine_risk_level(self, score: float) -> str:
        """Determina el nivel de riesgo basado en el score"""
        if score >= self.risk_thresholds['CRITICAL']:
            return 'CRITICAL'
        elif score >= self.risk_thresholds['HIGH']:
            return 'HIGH'
        elif score >= self.risk_thresholds['MEDIUM']:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _generate_recommendations(self, score: float, factor_scores: Dict[str, Any]) -> List[str]:
        """Genera recomendaciones basadas en el score de riesgo"""
        recommendations = []
        
        if score >= 80:
            recommendations.append("Requerir autenticación adicional (MFA, biometría)")
            recommendations.append("Solicitar aprobación del supervisor")
            recommendations.append("Monitorear sesión en tiempo real")
        
        elif score >= 60:
            recommendations.append("Requerir MFA")
            recommendations.append("Limitar duración de sesión")
            recommendations.append("Registrar todas las acciones")
        
        elif score >= 30:
            recommendations.append("Verificar identidad del usuario")
            recommendations.append("Monitorear actividad")
        
        # Recomendaciones específicas por factor
        for factor_name, factor_data in factor_scores.items():
            if factor_data['score'] > 0.7:
                if factor_name == 'location':
                    recommendations.append("Verificar ubicación del usuario")
                elif factor_name == 'device':
                    recommendations.append("Verificar estado de seguridad del dispositivo")
                elif factor_name == 'behavior':
                    recommendations.append("Investigar comportamiento sospechoso")
                elif factor_name == 'user':
                    recommendations.append("Revisar permisos del usuario")
                elif factor_name == 'resource':
                    recommendations.append("Verificar necesidad de acceso al recurso")
        
        return recommendations
    
    def _generate_cache_key(self, context: Dict[str, Any]) -> str:
        """Genera clave de cache para el contexto (MEJORA: Incluye tenant_id)"""
        # Crear clave basada en datos relevantes
        key_data = {
            'tenant_id': context.get('tenant_id', 'default'),  # MEJORA: Multi-tenant
            'user_id': context.get('user_id', ''),
            'client_ip': context.get('client_ip', ''),
            'resource': context.get('resource', ''),
            'user_agent': context.get('user_agent', '')
        }
        return hashlib.md5(json.dumps(key_data, sort_keys=True).encode()).hexdigest()
    
    def _save_evaluation_to_db(self, evaluation_id: str, context: Dict[str, Any], result: Dict[str, Any]):
        """Guarda evaluación en base de datos (MEJORA: Incluye tenant_id)"""
        try:
            cursor = self.db_conn.cursor()
            
            tenant_id = context.get('tenant_id', 'default')  # MEJORA: Multi-tenant
            
            cursor.execute('''
                INSERT INTO risk_evaluations 
                (id, tenant_id, session_id, user_id, client_ip, risk_score, risk_level, factors, timestamp, context)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                evaluation_id,
                tenant_id,  # MEJORA: Multi-tenant
                context.get('session_id', ''),
                context.get('user_id', ''),
                context.get('client_ip', ''),
                result['risk_score'],
                result['risk_level'],
                json.dumps(result['factor_scores']),
                result['timestamp'],
                json.dumps(context)
            ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error guardando evaluación en DB: {e}")
    
    def _create_high_risk_alert(self, evaluation_id: str, result: Dict[str, Any]):
        """Crea alerta de alto riesgo"""
        try:
            cursor = self.db_conn.cursor()
            
            alert_message = f"Alto riesgo detectado: Score {result['risk_score']}, Nivel {result['risk_level']}"
            
            cursor.execute('''
                INSERT INTO high_risk_alerts 
                (id, evaluation_id, risk_score, risk_level, alert_message, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                str(uuid.uuid4()),
                evaluation_id,
                result['risk_score'],
                result['risk_level'],
                alert_message,
                result['timestamp']
            ))
            
            self.db_conn.commit()
            
            logger.warning(f"Alerta de alto riesgo creada: {alert_message}")
            
        except Exception as e:
            logger.error(f"Error creando alerta de alto riesgo: {e}")
    
    def _update_history(self, result: Dict[str, Any]):
        """Actualiza historial de evaluaciones"""
        self.evaluation_history.append(result)
        
        # Mantener solo las últimas evaluaciones
        if len(self.evaluation_history) > self.max_history:
            self.evaluation_history.pop(0)
    
    def _risk_level_to_score(self, risk_level: str) -> float:
        """Convierte nivel de riesgo a score numérico"""
        mapping = {
            'LOW': 20.0,
            'MEDIUM': 50.0,
            'HIGH': 75.0,
            'CRITICAL': 95.0
        }
        return mapping.get(risk_level, 50.0)
    
    def _get_user_history(self, user_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Obtiene historial de evaluaciones de un usuario"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                SELECT context, risk_score, risk_level, timestamp
                FROM risk_evaluations
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (user_id, limit))
            
            rows = cursor.fetchall()
            history = []
            for row in rows:
                context_str, risk_score, risk_level, timestamp = row
                try:
                    context = json.loads(context_str) if context_str else {}
                    history.append({
                        'timestamp': timestamp,
                        'risk_score': risk_score,
                        'risk_level': risk_level,
                        **context
                    })
                except:
                    pass
            
            return history
        except Exception as e:
            logger.error(f"Error obteniendo historial de usuario: {e}")
            return []
    
    def get_risk_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de riesgo"""
        try:
            cursor = self.db_conn.cursor()
            
            # Total de evaluaciones
            cursor.execute('SELECT COUNT(*) FROM risk_evaluations')
            total_evaluations = cursor.fetchone()[0]
            
            # Evaluaciones por nivel de riesgo
            cursor.execute('''
                SELECT risk_level, COUNT(*) FROM risk_evaluations 
                GROUP BY risk_level
            ''')
            risk_level_counts = dict(cursor.fetchall())
            
            # Promedio de score de riesgo
            cursor.execute('SELECT AVG(risk_score) FROM risk_evaluations')
            avg_risk_score = cursor.fetchone()[0] or 0.0
            
            # Alertas de alto riesgo no reconocidas
            cursor.execute('''
                SELECT COUNT(*) FROM high_risk_alerts 
                WHERE acknowledged = FALSE
            ''')
            pending_alerts = cursor.fetchone()[0]
            
            return {
                'total_evaluations': total_evaluations,
                'risk_level_distribution': risk_level_counts,
                'average_risk_score': round(avg_risk_score, 2),
                'pending_alerts': pending_alerts,
                'recent_evaluations': len(self.evaluation_history)
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            return {}

class RiskEvaluatorHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el Risk Evaluator"""
    
    def __init__(self, *args, risk_evaluator: RiskEvaluator, **kwargs):
        self.risk_evaluator = risk_evaluator
        super().__init__(*args, **kwargs)
    
    def do_POST(self):
        """Maneja requests POST para evaluación de riesgo"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            if not post_data:
                self.send_error(400, "No data provided")
                return
            
            context = json.loads(post_data.decode())
            
            # Evaluar riesgo
            result = self.risk_evaluator.evaluate_risk(context)
            
            # Responder
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            self.wfile.write(json.dumps(result).encode())
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error en Risk Evaluator handler: {e}")
            self.send_error(500, "Internal Server Error")
    
    def do_GET(self):
        """Maneja requests GET para información del sistema"""
        if self.path == "/health":
            self._handle_health_check()
        elif self.path == "/stats":
            self._handle_statistics()
        elif self.path == "/metrics":
            self._handle_metrics()
        else:
            self.send_error(404, "Not Found")
    
    def _handle_health_check(self):
        """Endpoint de verificación de salud"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "ztna-risk-evaluator",
            "version": "1.0.0",
            "risk_factors": len(self.risk_evaluator.risk_factors)
        }
        
        self.wfile.write(json.dumps(health_status).encode())
    
    def _handle_statistics(self):
        """Endpoint de estadísticas de riesgo"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        stats = self.risk_evaluator.get_risk_statistics()
        
        response = {
            "statistics": stats,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        self.wfile.write(json.dumps(response).encode())
    
    def _handle_metrics(self):
        """Endpoint de métricas Prometheus"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        
        metrics = prometheus_client.generate_latest()
        self.wfile.write(metrics)

def main():
    """Función principal del Risk Evaluator"""
    try:
        # Configuración
        config = {
            'db_path': 'data/risk_evaluator.db',
            'cache_ttl': 300
        }
        
        # Crear Risk Evaluator
        risk_evaluator = RiskEvaluator(config)
        
        # Configurar servidor
        host = "0.0.0.0"
        port = 8002
        
        # Crear servidor HTTP con Risk Evaluator
        class HandlerWithEvaluator(RiskEvaluatorHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, risk_evaluator=risk_evaluator, **kwargs)
        
        server = HTTPServer((host, port), HandlerWithEvaluator)
        
        logger.info(f"Risk Evaluator iniciando en {host}:{port}")
        
        # Iniciar métricas Prometheus
        prometheus_client.start_http_server(9092)
        logger.info("Métricas Prometheus iniciadas en puerto 9092")
        
        # Ejecutar servidor
        server.serve_forever()
        
    except KeyboardInterrupt:
        logger.info("Risk Evaluator detenido por el usuario")
    except Exception as e:
        logger.error(f"Error fatal en Risk Evaluator: {e}")
        raise

if __name__ == "__main__":
    main()
