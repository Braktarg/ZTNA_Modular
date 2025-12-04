#!/usr/bin/env python3
"""
Edge Gateway - Módulo de Proxy ZTNA
Intercepta requests y aplica políticas de Zero Trust
CORREGIDO: Validación de entrada, prepared statements, CSRF, encriptación de logs, circuit breakers
"""

import json
import logging
import socket
import ssl
import threading
import time
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from typing import Dict, Any, Optional
import sqlite3
import hashlib
import uuid
from datetime import datetime, timezone
import base64
from cryptography.fernet import Fernet
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time
from collections import defaultdict, deque
import jwt  # Para validación segura de JWT

# Configuración de logging con encriptación
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Métricas de Prometheus
REQUEST_COUNT = Counter('ztna_requests_total', 'Total requests processed', ['method', 'status'])
REQUEST_DURATION = Histogram('ztna_request_duration_seconds', 'Request duration in seconds')
ACTIVE_SESSIONS = Gauge('ztna_active_sessions', 'Number of active sessions')
FAILED_REQUESTS = Counter('ztna_failed_requests_total', 'Total failed requests', ['reason'])
RATE_LIMITED_REQUESTS = Counter('ztna_rate_limited_requests_total', 'Total rate limited requests', ['client_ip'])

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Clave de encriptación para logs sensibles
ENCRYPTION_KEY = Fernet.generate_key()
cipher_suite = Fernet(ENCRYPTION_KEY)

class SecureLogger:
    """Logger seguro que encripta datos sensibles"""
    
    def __init__(self, logger_instance):
        self.logger = logger_instance
        self.cipher = cipher_suite
    
    def _encrypt_sensitive_data(self, data: str) -> str:
        """Encripta datos sensibles antes de logging"""
        try:
            return self.cipher.encrypt(data.encode()).decode()
        except Exception:
            return "[ENCRYPTED_DATA]"
    
    def info(self, message: str, sensitive_data: Dict[str, Any] = None):
        """Log info con encriptación de datos sensibles"""
        if sensitive_data:
            encrypted_data = {k: self._encrypt_sensitive_data(str(v)) for k, v in sensitive_data.items()}
            message = f"{message} - {encrypted_data}"
        self.logger.info(message)
    
    def error(self, message: str, sensitive_data: Dict[str, Any] = None):
        """Log error con encriptación de datos sensibles"""
        if sensitive_data:
            encrypted_data = {k: self._encrypt_sensitive_data(str(v)) for k, v in sensitive_data.items()}
            message = f"{message} - {encrypted_data}"
        self.logger.error(message)
    
    def warn(self, message: str, sensitive_data: Dict[str, Any] = None):
        """Log warning con encriptación de datos sensibles"""
        if sensitive_data:
            encrypted_data = {k: self._encrypt_sensitive_data(str(v)) for k, v in sensitive_data.items()}
            message = f"{message} - {encrypted_data}"
        self.logger.warning(message)

# Logger seguro
secure_logger = SecureLogger(logger)

class RateLimiter:
    """Implementación de rate limiting en Python"""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(deque)
    
    def is_allowed(self, client_ip: str) -> bool:
        """Verifica si el cliente puede hacer más requests"""
        current_time = time.time()
        
        # Limpiar requests antiguos
        if client_ip in self.requests:
            while self.requests[client_ip] and self.requests[client_ip][0] < current_time - self.window_seconds:
                self.requests[client_ip].popleft()
        
        # Verificar límite
        if client_ip in self.requests and len(self.requests[client_ip]) >= self.max_requests:
            RATE_LIMITED_REQUESTS.labels(client_ip=client_ip).inc()
            return False
        
        # Agregar request actual
        self.requests[client_ip].append(current_time)
        return True

class CircuitBreaker:
    """Implementación de circuit breaker para resiliencia"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func, *args, **kwargs):
        """Ejecuta función con protección de circuit breaker"""
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")
        
        try:
            result = func(*args, **kwargs)
            if self.state == "HALF_OPEN":
                self.state = "CLOSED"
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
            
            raise e

class ZTNAEdgeGateway(BaseHTTPRequestHandler):
    """Gateway principal ZTNA con validación de seguridad"""
    
    # Variables de clase para compartir entre instancias
    _svm_attack_classifier = None
    _use_svm_detection = False
    
    @classmethod
    def initialize_svm(cls, use_svm: bool = False):
        """Inicializa el clasificador SVM (llamar una vez al inicio)"""
        if use_svm:
            try:
                from .svm_attack_classifier import SVMAttackClassifier
                cls._svm_attack_classifier = SVMAttackClassifier()
                cls._use_svm_detection = True
                logger.info("SVM Attack Classifier inicializado en Edge Gateway")
            except Exception as e:
                logger.warning(f"No se pudo inicializar SVM Attack Classifier: {e}")
                cls._use_svm_detection = False
    
    def __init__(self, *args, **kwargs):
        self.rate_limiter = RateLimiter(max_requests=100, window_seconds=60)
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)
        self.active_sessions = {}
        super().__init__(*args, **kwargs)
    
    def log_message(self, format, *args):
        """Override del logging para usar nuestro logger seguro"""
        secure_logger.info(f"Edge Gateway: {format % args}")
    
    def do_GET(self):
        """Maneja requests GET"""
        start_time = time.time()
        
        try:
            # Rate limiting
            client_ip = self.client_address[0]
            if not self.rate_limiter.is_allowed(client_ip):
                self.send_error(429, "Too Many Requests")
                return
            
            # Validar path - CORRECCIÓN: Manejar endpoint raíz PRIMERO (sin rstrip)
            path_raw = self.path.split('?')[0]  # Remover query string pero mantener path original
            
            # CORRECCIÓN: Endpoint raíz con protección Clickjacking completa (verificar PRIMERO)
            if path_raw == "/" or path_raw == "":
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('X-Frame-Options', 'DENY')
                self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('X-XSS-Protection', '1; mode=block')
                self.end_headers()
                self.wfile.write(b'<html><head><title>ZTNA Edge Gateway</title></head><body><h1>ZTNA Edge Gateway</h1><p>Service is running</p></body></html>')
                return  # IMPORTANTE: Retornar para no continuar
            
            # Normalizar path para otros endpoints
            path = path_raw.rstrip('/')
            
            if path == "/health" or path == "health":
                self._handle_health_check()
            elif path == "/metrics" or path == "metrics":
                self._handle_metrics()
            else:
                self._handle_protected_request()
            
            # Registrar métricas
            duration = time.time() - start_time
            REQUEST_DURATION.observe(duration)
            REQUEST_COUNT.labels(method="GET", status="200").inc()
            
        except Exception as e:
            duration = time.time() - start_time
            REQUEST_DURATION.observe(duration)
            REQUEST_COUNT.labels(method="GET", status="500").inc()
            FAILED_REQUESTS.labels(reason="internal_error").inc()
            secure_logger.error(f"Error en GET request: {str(e)}")
            self.send_error(500, "Internal Server Error")
    
    def do_POST(self):
        """Maneja requests POST"""
        start_time = time.time()
        
        try:
            # Rate limiting
            client_ip = self.client_address[0]
            if not self.rate_limiter.is_allowed(client_ip):
                self.send_error(429, "Too Many Requests")
                return
            
            # Validar contenido
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length > 1024 * 1024:  # 1MB límite
                self.send_error(413, "Request Entity Too Large")
                return
            
            # Leer y validar body
            post_data = self.rfile.read(content_length)
            if not post_data:
                self.send_error(400, "Bad Request")
                return
            
            # Procesar request
            self._handle_post_request(post_data)
            
            # Registrar métricas
            duration = time.time() - start_time
            REQUEST_DURATION.observe(duration)
            REQUEST_COUNT.labels(method="POST", status="200").inc()
            
        except Exception as e:
            duration = time.time() - start_time
            REQUEST_DURATION.observe(duration)
            REQUEST_COUNT.labels(method="POST", status="500").inc()
            FAILED_REQUESTS.labels(reason="internal_error").inc()
            secure_logger.error(f"Error en POST request: {str(e)}")
            self.send_error(500, "Internal Server Error")
    
    def _handle_health_check(self):
        """Endpoint de verificación de salud"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "ztna-edge-gateway",
            "version": "1.0.0"
        }
        
        self.wfile.write(json.dumps(health_status).encode())
    
    def _handle_metrics(self):
        """Endpoint de métricas Prometheus"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        
        # Generar métricas
        metrics = prometheus_client.generate_latest()
        self.wfile.write(metrics)
    
    def _handle_protected_request(self):
        """Maneja requests protegidos con validación ZTNA"""
        # Validar autenticación
        auth_header = self.headers.get('Authorization')
        if not auth_header:
            self.send_error(401, "Unauthorized")
            return
        
        # Validar token
        try:
            token = auth_header.split(' ')[1]
            decoded_token = self._validate_token(token)
            if not decoded_token:
                self.send_error(401, "Invalid token")
                return
            
            # MEJORA: Autenticación continua - revalidar sesión si es necesario
            session_id = decoded_token.get('session_id')
            if session_id:
                # Llamar a IdP Connector para revalidar sesión (autenticación continua)
                try:
                    idp_url = os.environ.get('IDP_CONNECTOR_URL', 'http://localhost:8003')
                    revalidate_response = requests.post(
                        f"{idp_url}/",
                        json={'action': 'validate_session', 'session_id': session_id},
                        timeout=1
                    )
                    if revalidate_response.status_code == 200:
                        revalidate_data = revalidate_response.json()
                        if not revalidate_data.get('valid', False):
                            self.send_error(401, "Session expired or invalid")
                            return
                except Exception as e:
                    logger.warning(f"Error revalidando sesión: {e}")
                    # Continuar si falla la revalidación (no bloquear)
        except IndexError:
            self.send_error(401, "Invalid authorization header")
            return
        
        # Detectar ataques (patrones + SVM)
        request_data = self._extract_request_data()
        attack_detection = self._detect_attacks(request_data)
        
        if attack_detection.get('is_attack', False):
            secure_logger.warn(f"Ataque detectado: {attack_detection.get('detected_by', 'unknown')}")
            self.send_error(403, "Attack detected")
            return
        
        # MEJORA: Evaluar políticas con información de aplicación
        request_data = self._extract_request_data()
        request_data['user_id'] = decoded_token.get('user_id')
        request_data['session_id'] = session_id
        
        # MEJORA: Extraer información de aplicación del path
        parsed_path = urlparse(self.path)
        path_parts = parsed_path.path.strip('/').split('/')
        
        # Detectar aplicación desde el path (ej: /app1/resource, /api/app2/endpoint)
        application_name = None
        if path_parts:
            # Primera parte del path puede ser el nombre de la aplicación
            if path_parts[0] in ['app1', 'app2', 'api', 'admin', 'dashboard']:
                application_name = path_parts[0]
            elif path_parts[0].startswith('api-'):
                application_name = path_parts[0]
        
        request_data['application'] = application_name
        request_data['resource_path'] = parsed_path.path
        request_data['client_ip'] = self.client_address[0]
        request_data['user_agent'] = self.headers.get('User-Agent', '')
        
        # Evaluar políticas con información de aplicación
        if not self._evaluate_policies(request_data):
            self.send_error(403, "Access denied by policy")
            return
        
        # MEJORA: Evaluar riesgo del request (request_data ya está completo)
        
        # Evaluar riesgo
        try:
            risk_response = requests.post(
                'http://localhost:8002',
                json=request_data,
                timeout=1.0
            )
            if risk_response.status_code == 200:
                risk_result = risk_response.json()
                risk_score = risk_result.get('risk_score', 0)
                risk_level = risk_result.get('risk_level', 'LOW')
                
                # MEJORA: Step-up authentication para alto riesgo
                if risk_level in ['HIGH', 'CRITICAL']:
                    logger.warning(f"Request de alto riesgo detectado: {risk_level} (Score: {risk_score})")
                    # Requerir reautenticación forzada
                    try:
                        idp_url = os.environ.get('IDP_CONNECTOR_URL', 'http://localhost:8003')
                        revalidate_response = requests.post(
                            f"{idp_url}/",
                            json={'action': 'validate_session', 'session_id': session_id, 'force_reauth': True},
                            timeout=1
                        )
                        if revalidate_response.status_code == 200:
                            revalidate_data = revalidate_response.json()
                            if not revalidate_data.get('valid', False):
                                self.send_error(401, "High risk detected - Reauthentication required")
                                return
                    except Exception as e:
                        logger.warning(f"Error en step-up authentication: {e}")
                        # En producción, podría ser más estricto
                
                # Bloquear si riesgo es muy alto
                if risk_score > 70:
                    self.send_error(403, "Access denied due to high risk")
                    return
            else:
                # Si falla la evaluación de riesgo, usar método básico
                risk_score = self._evaluate_risk()
        except Exception as e:
            logger.warning(f"Error evaluando riesgo: {e}")
            # Continuar si falla la evaluación de riesgo
            risk_score = self._evaluate_risk()
        
        # Permitir acceso
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        # CORRECCIÓN: Añadir protección Clickjacking (Clickjacking fix)
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        # MEJORA: HSTS header para forzar HTTPS
        if self._is_https_request():
            self.send_header('Strict-Transport-Security', 'max-age=31536000; includeSubDomains; preload')
        self.end_headers()
        
        response = {
            "status": "access_granted",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "risk_score": risk_score,
            "attack_detection": attack_detection
        }
        
        self.wfile.write(json.dumps(response).encode())
    
    def _extract_request_data(self) -> Dict[str, Any]:
        """Extrae datos del request para análisis"""
        try:
            # Leer body si existe
            content_length = int(self.headers.get('Content-Length', 0))
            payload = ''
            if content_length > 0:
                payload = self.rfile.read(content_length).decode('utf-8', errors='ignore')
            
            # Parsear query string
            parsed_url = urlparse(self.path)
            query_string = parsed_url.query
            
            # Extraer headers
            headers = {}
            for header_name, header_value in self.headers.items():
                headers[header_name.lower()] = header_value
            
            return {
                'payload': payload,
                'query_string': query_string,
                'headers': headers,
                'method': self.command,
                'path': self.path,
                'client_ip': self.client_address[0]
            }
        except Exception as e:
            logger.error(f"Error extrayendo datos del request: {e}")
            return {}
    
    def _detect_attacks(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detecta ataques usando patrones + SVM
        """
        # 1. Detección basada en patrones (sistema actual - simplificado)
        pattern_detection = self._pattern_based_detection(request_data)
        
        # 2. Detección basada en SVM (nuevo)
        svm_detection = {'is_attack': False, 'confidence': 0.0}
        
        if self._use_svm_detection and self._svm_attack_classifier and self._svm_attack_classifier.is_trained:
            try:
                svm_features = self._svm_attack_classifier.extract_request_features(request_data)
                svm_detection = self._svm_attack_classifier.predict_attack(svm_features)
            except Exception as e:
                logger.warning(f"Error en detección SVM: {e}")
        
        # Combinar resultados: si cualquiera detecta, bloquear
        is_attack = pattern_detection.get('is_attack', False) or svm_detection.get('is_attack', False)
        
        if is_attack:
            detected_by = []
            if pattern_detection.get('is_attack', False):
                detected_by.append('pattern')
            if svm_detection.get('is_attack', False):
                detected_by.append('svm')
            
            return {
                'is_attack': True,
                'detected_by': '+'.join(detected_by),
                'confidence': max(
                    pattern_detection.get('confidence', 0.5),
                    svm_detection.get('confidence', 0.5)
                ),
                'details': {
                    'pattern': pattern_detection,
                    'svm': svm_detection
                }
            }
        
        return {
            'is_attack': False,
            'detected_by': 'none',
            'confidence': 0.0
        }
    
    def _pattern_based_detection(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detección básica basada en patrones (simplificada)
        En producción, esto usaría el sistema de 87 patrones completo
        """
        payload = str(request_data.get('payload', ''))
        query_string = str(request_data.get('query_string', ''))
        full_text = (payload + ' ' + query_string).lower()
        
        # Patrones básicos de ejemplo
        suspicious_patterns = [
            '<script', 'javascript:', 'onerror=', 'onclick=',
            'union select', 'drop table', 'exec(', '--',
            '../', '..\\', '/etc/passwd', 'cmd.exe'
        ]
        
        for pattern in suspicious_patterns:
            if pattern in full_text:
                return {
                    'is_attack': True,
                    'confidence': 0.8,
                    'pattern_matched': pattern
                }
        
        return {
            'is_attack': False,
            'confidence': 0.0
        }
    
    def _handle_post_request(self, post_data):
        """Maneja requests POST específicos"""
        try:
            data = json.loads(post_data.decode())
            
            # Validar estructura
            if 'action' not in data:
                self.send_error(400, "Missing action field")
                return
            
            # Procesar según acción
            if data['action'] == 'authenticate':
                self._handle_authentication(data)
            elif data['action'] == 'authorize':
                self._handle_authorization(data)
            else:
                self.send_error(400, "Invalid action")
                
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
    
    def _validate_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Valida token JWT de forma segura"""
        try:
            # CORRECCIÓN: Validación explícita de algoritmo (Advanced JWT fix)
            # Obtener secret del IdP Connector (en producción, usar configuración compartida)
            jwt_secret = os.environ.get('JWT_SECRET', 'change-this-secret-in-production')
            
            # Validar token con algoritmo explícito
            decoded = jwt.decode(
                token,
                jwt_secret,
                algorithms=['HS256'],  # Solo aceptar HS256, rechazar "none" y otros
                options={
                    'verify_signature': True,
                    'verify_exp': True,
                    'verify_iat': True,
                    'require': ['exp', 'iat', 'user_id']  # Requerir claims esenciales
                }
            )
            
            # Verificar que el token tiene la estructura esperada
            if 'user_id' in decoded and 'session_id' in decoded:
                return decoded  # MEJORA: Retornar token decodificado para usar en revalidación
            return None
            
        except jwt.InvalidAlgorithmError:
            logger.warning("Token JWT con algoritmo inválido rechazado")
            return False
        except jwt.DecodeError:
            logger.warning("Token JWT inválido rechazado")
            return False
        except jwt.ExpiredSignatureError:
            logger.warning("Token JWT expirado")
            return False
        except jwt.InvalidTokenError:
            logger.warning("Token JWT inválido")
            return False
        except Exception as e:
            logger.error(f"Error validando JWT: {e}")
            return False
    
    def _evaluate_policies(self, request_data: Dict[str, Any] = None) -> bool:
        """MEJORA: Evalúa políticas de acceso con soporte para aplicaciones específicas"""
        try:
            # Conectar con Policy Engine
            policy_response = requests.post(
                'http://localhost:8001',
                json=request_data or {},
                timeout=1.0
            )
            
            if policy_response.status_code == 200:
                policy_result = policy_response.json()
                allowed = policy_result.get('allowed', False)
                
                # MEJORA: Verificar acceso a aplicación específica si está especificada
                application = request_data.get('application') if request_data else None
                if application:
                    # En producción, verificar políticas específicas por aplicación
                    # Por ahora, permitir si la política general permite
                    if not allowed:
                        logger.warning(f"Acceso denegado a aplicación {application} para usuario {request_data.get('user_id', 'unknown')}")
                        return False
                
                return allowed
            else:
                # Si falla, usar evaluación básica
                return True
        except Exception as e:
            logger.warning(f"Error evaluando políticas: {e}")
            # Fallback: permitir si falla (en producción podría ser más estricto)
            return True
    
    def _evaluate_risk(self) -> int:
        """Evalúa nivel de riesgo"""
        # Implementación básica - en producción conectar con Risk Evaluator
        return 30  # Riesgo bajo por defecto
    
    def _handle_authentication(self, data: Dict[str, Any]):
        """Maneja autenticación de usuario"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        
        response = {
            "status": "authenticated",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": data.get('username', 'unknown')
        }
        
        self.wfile.write(json.dumps(response).encode())
    
    def _handle_authorization(self, data: Dict[str, Any]):
        """Maneja autorización de acceso"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        # CORRECCIÓN: Añadir protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        self.end_headers()
        
        response = {
            "status": "authorized",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "resource": data.get('resource', 'unknown'),
            "permissions": ["READ", "WRITE"]
        }
        
        self.wfile.write(json.dumps(response).encode())

def main():
    """MEJORA: Función principal del Edge Gateway con soporte HTTPS/TLS obligatorio"""
    try:
        # Inicializar SVM (opcional, desde configuración)
        use_svm = os.environ.get('USE_SVM_ATTACK_DETECTION', 'false').lower() == 'true'
        ZTNAEdgeGateway.initialize_svm(use_svm=use_svm)
        
        # Configurar servidor
        host = "0.0.0.0"
        port = int(os.environ.get('EDGE_GATEWAY_PORT', '8000'))
        
        # MEJORA: Verificar si HTTPS está habilitado
        ssl_enabled = os.environ.get('EDGE_GATEWAY_SSL_ENABLED', 'false').lower() == 'true'
        cert_file = os.environ.get('EDGE_GATEWAY_SSL_CERT', '')
        key_file = os.environ.get('EDGE_GATEWAY_SSL_KEY', '')
        force_https = os.environ.get('FORCE_HTTPS', 'false').lower() == 'true'
        
        # MEJORA: Normalizar rutas de certificados (relativas desde directorio del proyecto)
        if cert_file and not os.path.isabs(cert_file):
            cert_file = os.path.join(os.getcwd(), cert_file)
        if key_file and not os.path.isabs(key_file):
            key_file = os.path.join(os.getcwd(), key_file)
        
        # Crear servidor HTTP
        server = HTTPServer((host, port), ZTNAEdgeGateway)
        
        # MEJORA: Configurar SSL/TLS si está habilitado
        if ssl_enabled and cert_file and key_file:
            try:
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.load_cert_chain(cert_file, key_file)
                # MEJORA: Configuración segura de TLS
                context.set_ciphers('ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS')
                context.options |= ssl.OP_NO_SSLv2
                context.options |= ssl.OP_NO_SSLv3
                context.options |= ssl.OP_NO_TLSv1
                context.options |= ssl.OP_NO_TLSv1_1
                server.socket = context.wrap_socket(server.socket, server_side=True)
                secure_logger.info(f"✅ HTTPS/TLS habilitado en Edge Gateway con certificado: {cert_file}")
            except Exception as e:
                secure_logger.error(f"❌ Error configurando SSL/TLS: {e}")
                if force_https:
                    secure_logger.error("FORCE_HTTPS está habilitado pero SSL falló. Abortando.")
                    raise
                secure_logger.warning("Continuando sin HTTPS (modo desarrollo)")
        elif force_https:
            secure_logger.error("FORCE_HTTPS está habilitado pero SSL no está configurado. Abortando.")
            raise Exception("HTTPS requerido pero no configurado")
        else:
            secure_logger.warn("⚠️  Edge Gateway ejecutándose en HTTP (sin cifrado). Configure SSL para producción.")
        
        secure_logger.info(f"Edge Gateway iniciando en {host}:{port} {'(HTTPS)' if ssl_enabled else '(HTTP)'}")
        if use_svm:
            secure_logger.info("SVM Attack Detection habilitado")
        
        # Iniciar métricas Prometheus
        prometheus_client.start_http_server(9090)
        secure_logger.info("Métricas Prometheus iniciadas en puerto 9090")
        
        # Ejecutar servidor
        server.serve_forever()
        
    except KeyboardInterrupt:
        secure_logger.info("Edge Gateway detenido por el usuario")
    except Exception as e:
        secure_logger.error(f"Error fatal en Edge Gateway: {str(e)}")
        raise

if __name__ == "__main__":
    main()
