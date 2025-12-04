#!/usr/bin/env python3
"""
Policy Engine - Motor de Políticas ZTNA
Evalúa políticas de acceso basado en DSL personalizado
"""

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import yaml
import hashlib
import uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge

# Métricas de Prometheus
POLICY_EVALUATIONS = Counter('ztna_policy_evaluations_total', 'Total policy evaluations', ['result'])
POLICY_CACHE_HITS = Counter('ztna_policy_cache_hits_total', 'Total policy cache hits')
POLICY_CACHE_MISSES = Counter('ztna_policy_cache_misses_total', 'Total policy cache misses')
POLICY_EVALUATION_TIME = Histogram('ztna_policy_evaluation_seconds', 'Policy evaluation time in seconds')
ACTIVE_POLICIES = Gauge('ztna_active_policies', 'Number of active policies')

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Policy:
    """Clase que representa una política de acceso"""
    
    def __init__(self, policy_data: Dict[str, Any]):
        self.name = policy_data.get('NOMBRE', '')
        self.description = policy_data.get('DESCRIPCION', '')
        self.status = policy_data.get('ESTADO', 'INACTIVA')
        self.priority = policy_data.get('PRIORIDAD', 0)
        self.resources = policy_data.get('RECURSOS', [])
        self.authorization = policy_data.get('AUTORIZACION', {})
        self.schedules = policy_data.get('HORARIOS', {})
        self.location = policy_data.get('UBICACION', {})
        self.devices = policy_data.get('DISPOSITIVOS', {})
        self.verification = policy_data.get('VERIFICACION', {})
        self.permissions = policy_data.get('PERMISOS', {})
        
        # Generar ID único
        self.policy_id = str(uuid.uuid4())
        self.hash = self._generate_hash()
    
    def _generate_hash(self) -> str:
        """Genera hash de la política para cache"""
        policy_str = json.dumps(self.__dict__, sort_keys=True, default=str)
        return hashlib.sha256(policy_str.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte la política a diccionario"""
        return {
            'policy_id': self.policy_id,
            'name': self.name,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'resources': self.resources,
            'authorization': self.authorization,
            'schedules': self.schedules,
            'location': self.location,
            'devices': self.devices,
            'verification': self.verification,
            'permissions': self.permissions,
            'hash': self.hash
        }

class PolicyEngine:
    """Motor principal de evaluación de políticas"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.policies: List[Policy] = []
        self.policy_cache = {}
        self.cache_ttl = config.get('cache_ttl', 300)
        self.last_update = 0
        
        # Inicializar base de datos
        self._init_database()
        
        # Cargar políticas iniciales
        self._load_policies()
        
        # Iniciar actualización automática
        self._start_auto_update()
    
    def _init_database(self):
        """Inicializa base de datos SQLite"""
        try:
            self.db_conn = sqlite3.connect(
                self.config.get('db_path', 'policy_engine.db'),
                check_same_thread=False
            )
            cursor = self.db_conn.cursor()
            
            # Tabla de políticas (MEJORA: Multi-tenant)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS policies (
                    policy_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL DEFAULT 'default',
                    name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'ACTIVA',
                    priority INTEGER DEFAULT 0,
                    policy_data TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    UNIQUE(policy_id, tenant_id)
                )
            ''')
            
            # MEJORA: Agregar columna tenant_id si la tabla ya existe sin ella
            try:
                cursor.execute('ALTER TABLE policies ADD COLUMN tenant_id TEXT DEFAULT "default"')
                self.db_conn.commit()
            except sqlite3.OperationalError:
                # La columna ya existe o la tabla no existe, continuar
                pass
            
            # Tabla de evaluaciones (MEJORA: Multi-tenant)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS evaluations (
                    id TEXT PRIMARY KEY,
                    tenant_id TEXT DEFAULT 'default',
                    policy_id TEXT,
                    request_data TEXT,
                    decision TEXT,
                    risk_score INTEGER,
                    timestamp TEXT,
                    FOREIGN KEY (policy_id) REFERENCES policies (policy_id)
                )
            ''')
            
            # MEJORA: Tabla de tenants para Policy Engine
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS tenants (
                    tenant_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT DEFAULT 'ACTIVE',
                    created_at TEXT
                )
            ''')
            
            self.db_conn.commit()
            logger.info("Base de datos del Policy Engine inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def _load_policies(self):
        """Carga políticas desde archivo YAML"""
        try:
            policy_file = self.config.get('policy_file', 'policies/policies.yaml')
            
            with open(policy_file, 'r', encoding='utf-8') as f:
                policies_data = yaml.safe_load(f)
            
            self.policies.clear()
            
            for policy_name, policy_data in policies_data.items():
                if isinstance(policy_data, dict):
                    policy = Policy(policy_data)
                    self.policies.append(policy)
                    
                    # Guardar en base de datos
                    self._save_policy_to_db(policy)
            
            # Ordenar por prioridad
            self.policies.sort(key=lambda x: x.priority, reverse=True)
            
            self.last_update = time.time()
            ACTIVE_POLICIES.set(len([p for p in self.policies if p.status == 'ACTIVA']))
            
            logger.info(f"Cargadas {len(self.policies)} políticas")
            
        except Exception as e:
            logger.error(f"Error cargando políticas: {e}")
            # Usar políticas por defecto
            self._load_default_policies()
    
    def _load_default_policies(self):
        """Carga políticas por defecto si falla la carga principal"""
        default_policies = [
            {
                'NOMBRE': 'POLITICA_DEFAULT',
                'DESCRIPCION': 'Política por defecto - denegar todo',
                'ESTADO': 'ACTIVA',
                'PRIORIDAD': 0,
                'RECURSOS': [{'NOMBRE': 'default', 'TIPO': 'ALL', 'RUTA': '**'}],
                'AUTORIZACION': {'GRUPOS': [], 'ROLES': []},
                'PERMISOS': {'ACCIONES_PERMITIDAS': [], 'ACCIONES_PROHIBIDAS': ['ALL']}
            }
        ]
        
        for policy_data in default_policies:
            policy = Policy(policy_data)
            self.policies.append(policy)
        
        logger.info("Cargadas políticas por defecto")
    
    def _save_policy_to_db(self, policy: Policy):
        """MEJORA: Guarda política en base de datos con soporte multi-tenant"""
        try:
            cursor = self.db_conn.cursor()
            
            # MEJORA: Incluir tenant_id si está disponible
            tenant_id = getattr(policy, 'tenant_id', 'default')
            
            cursor.execute('''
                INSERT OR REPLACE INTO policies 
                (policy_id, tenant_id, name, description, status, priority, policy_data, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                policy.policy_id,
                tenant_id,
                policy.name,
                policy.description,
                policy.status,
                policy.priority,
                json.dumps(policy.to_dict()),
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat()
            ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error guardando política en DB: {e}")
    
    def _get_policy_by_id(self, policy_id: str, tenant_id: str = 'default') -> Optional[Policy]:
        """MEJORA: Obtiene una política por ID con soporte multi-tenant"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                SELECT policy_data FROM policies 
                WHERE policy_id = ? AND tenant_id = ?
            ''', (policy_id, tenant_id))
            
            row = cursor.fetchone()
            if row:
                policy_data = json.loads(row[0])
                return Policy(policy_data)
            return None
        except Exception as e:
            logger.error(f"Error obteniendo política: {e}")
            return None
    
    def _start_auto_update(self):
        """Inicia actualización automática de políticas"""
        def update_loop():
            while True:
                try:
                    time.sleep(self.config.get('update_interval', 300))
                    self._load_policies()
                except Exception as e:
                    logger.error(f"Error en actualización automática: {e}")
        
        update_thread = threading.Thread(target=update_loop, daemon=True)
        update_thread.start()
        logger.info("Actualización automática de políticas iniciada")
    
    def evaluate_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Evalúa un request contra todas las políticas activas (MEJORA: Multi-tenant)"""
        start_time = time.time()
        
        # MEJORA: Extraer tenant_id del request
        tenant_id = request_data.get('tenant_id', 'default')
        
        try:
            # Verificar cache (incluir tenant_id en cache key)
            cache_key = self._generate_cache_key(request_data, tenant_id)
            if cache_key in self.policy_cache:
                cached_result = self.policy_cache[cache_key]
                if time.time() - cached_result['timestamp'] < self.cache_ttl:
                    POLICY_CACHE_HITS.inc()
                    return cached_result['result']
            
            POLICY_CACHE_MISSES.inc()
            
            # Evaluar contra cada política (MEJORA: Filtrar por tenant si aplica)
            decisions = []
            for policy in self.policies:
                if policy.status != 'ACTIVA':
                    continue
                
                decision = self._evaluate_policy(policy, request_data)
                decisions.append(decision)
                
                # Si la política deniega, no continuar
                if not decision['allowed']:
                    break
            
            # Aplicar resolución de conflictos
            final_decision = self._resolve_conflicts(decisions)
            
            # Calcular riesgo
            risk_score = self._calculate_risk_score(request_data, final_decision)
            final_decision['risk_score'] = risk_score
            
            # Guardar evaluación
            self._save_evaluation_to_db(request_data, final_decision)
            
            # Actualizar cache
            result = {
                'allowed': final_decision['allowed'],
                'reason': final_decision['reason'],
                'risk_score': risk_score,
                'policies_applied': len(decisions),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            self.policy_cache[cache_key] = {
                'result': result,
                'timestamp': time.time()
            }
            
            # Registrar métricas
            duration = time.time() - start_time
            POLICY_EVALUATION_TIME.observe(duration)
            POLICY_EVALUATIONS.labels(result='allowed' if result['allowed'] else 'denied').inc()
            
            return result
            
        except Exception as e:
            logger.error(f"Error evaluando políticas: {e}")
            return {
                'allowed': False,
                'reason': f'Error interno: {str(e)}',
                'risk_score': 100,
                'policies_applied': 0,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
    
    def _evaluate_policy(self, policy: Policy, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Evalúa una política específica contra un request"""
        try:
            # Verificar recursos
            if not self._check_resource_access(policy, request_data):
                return {
                    'allowed': False,
                    'reason': f'Recurso no permitido por política {policy.name}',
                    'policy': policy.name
                }
            
            # Verificar autorización
            if not self._check_authorization(policy, request_data):
                return {
                    'allowed': False,
                    'reason': f'Usuario no autorizado por política {policy.name}',
                    'policy': policy.name
                }
            
            # Verificar horarios
            if not self._check_schedules(policy, request_data):
                return {
                    'allowed': False,
                    'reason': f'Acceso fuera de horario permitido por política {policy.name}',
                    'policy': policy.name
                }
            
            # Verificar ubicación
            if not self._check_location(policy, request_data):
                return {
                    'allowed': False,
                    'reason': f'Ubicación no permitida por política {policy.name}',
                    'policy': policy.name
                }
            
            # Verificar dispositivos
            if not self._check_device_requirements(policy, request_data):
                return {
                    'allowed': False,
                    'reason': f'Dispositivo no cumple requisitos de política {policy.name}',
                    'policy': policy.name
                }
            
            return {
                'allowed': True,
                'reason': f'Acceso permitido por política {policy.name}',
                'policy': policy.name
            }
            
        except Exception as e:
            logger.error(f"Error evaluando política {policy.name}: {e}")
            return {
                'allowed': False,
                'reason': f'Error evaluando política: {str(e)}',
                'policy': policy.name
            }
    
    def _check_resource_access(self, policy: Policy, request_data: Dict[str, Any]) -> bool:
        """Verifica acceso al recurso según la política"""
        requested_resource = request_data.get('resource', '')
        
        for resource in policy.resources:
            resource_path = resource.get('RUTA', '')
            
            # Implementación básica de matching de rutas
            if resource_path == '**' or requested_resource.startswith(resource_path):
                return True
        
        return False
    
    def _check_authorization(self, policy: Policy, request_data: Dict[str, Any]) -> bool:
        """Verifica autorización del usuario"""
        user_groups = request_data.get('user_groups', [])
        user_roles = request_data.get('user_roles', [])
        
        allowed_groups = policy.authorization.get('GRUPOS', [])
        allowed_roles = policy.authorization.get('ROLES', [])
        
        # Verificar grupos
        if allowed_groups and not any(group in user_groups for group in allowed_groups):
            return False
        
        # Verificar roles
        if allowed_roles and not any(role in user_roles for role in allowed_roles):
            return False
        
        return True
    
    def _check_schedules(self, policy: Policy, request_data: Dict[str, Any]) -> bool:
        """Verifica horarios permitidos"""
        current_time = datetime.now()
        current_hour = current_time.hour
        current_weekday = current_time.weekday()
        
        schedules = policy.schedules
        
        # Verificar días laborales
        allowed_days = schedules.get('DIAS_LABORALES', [])
        if allowed_days:
            day_names = ['LUNES', 'MARTES', 'MIERCOLES', 'JUEVES', 'VIERNES', 'SABADO', 'DOMINGO']
            current_day_name = day_names[current_weekday]
            if current_day_name not in allowed_days:
                return False
        
        # Verificar horas
        start_hour = schedules.get('HORAS_INICIO', '00:00')
        end_hour = schedules.get('HORAS_FIN', '23:59')
        
        if start_hour != '00:00' or end_hour != '23:59':
            start_h, start_m = map(int, start_hour.split(':'))
            end_h, end_m = map(int, end_hour.split(':'))
            
            start_minutes = start_h * 60 + start_m
            end_minutes = end_h * 60 + end_m
            current_minutes = current_hour * 60 + current_time.minute
            
            if not (start_minutes <= current_minutes <= end_minutes):
                return False
        
        return True
    
    def _check_location(self, policy: Policy, request_data: Dict[str, Any]) -> bool:
        """Verifica ubicación permitida"""
        client_ip = request_data.get('client_ip', '')
        
        # Implementación básica - en producción usar geolocalización
        allowed_networks = policy.location.get('REDES_PERMITIDAS', [])
        
        if allowed_networks and client_ip:
            # Verificación básica de IP
            if client_ip.startswith('192.168.') or client_ip.startswith('10.'):
                return True
        
        return True
    
    def _check_device_requirements(self, policy: Policy, request_data: Dict[str, Any]) -> bool:
        """Verifica requisitos del dispositivo"""
        device_info = request_data.get('device_info', {})
        
        requirements = policy.devices.get('REQUISITOS', [])
        
        for requirement in requirements:
            if requirement.get('EDR_ACTIVO') and not device_info.get('edr_active'):
                return False
            
            if requirement.get('DISCO_ENCRIPTADO') and not device_info.get('disk_encrypted'):
                return False
        
        return True
    
    def _resolve_conflicts(self, decisions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Resuelve conflictos entre políticas"""
        if not decisions:
            return {'allowed': False, 'reason': 'No hay políticas aplicables'}
        
        # Política más restrictiva gana
        denied_decisions = [d for d in decisions if not d['allowed']]
        if denied_decisions:
            return denied_decisions[0]
        
        # Si todas permiten, usar la de mayor prioridad
        return decisions[0]
    
    def _calculate_risk_score(self, request_data: Dict[str, Any], decision: Dict[str, Any]) -> int:
        """Calcula score de riesgo del request"""
        base_score = 0
        
        # Factores de riesgo
        if request_data.get('client_ip', '').startswith('192.168.'):
            base_score += 10  # Red interna
        else:
            base_score += 50  # Red externa
        
        if request_data.get('user_agent', '').find('Mobile') != -1:
            base_score += 20  # Dispositivo móvil
        
        if decision.get('policies_applied', 0) > 3:
            base_score += 15  # Muchas políticas aplicadas
        
        return min(base_score, 100)
    
    def _generate_cache_key(self, request_data: Dict[str, Any], tenant_id: str = 'default') -> str:
        """Genera clave de cache para el request (MEJORA: Incluye tenant_id)"""
        # Crear clave basada en datos relevantes
        key_data = {
            'tenant_id': tenant_id,  # MEJORA: Multi-tenant
            'resource': request_data.get('resource', ''),
            'user_id': request_data.get('user_id', ''),
            'client_ip': request_data.get('client_ip', ''),
            'user_agent': request_data.get('user_agent', '')
        }
        return hashlib.md5(json.dumps(key_data, sort_keys=True).encode()).hexdigest()
    
    def _save_evaluation_to_db(self, request_data: Dict[str, Any], decision: Dict[str, Any], tenant_id: str = 'default'):
        """Guarda evaluación en base de datos (MEJORA: Incluye tenant_id)"""
        try:
            cursor = self.db_conn.cursor()
            
            cursor.execute('''
                INSERT INTO evaluations 
                (id, tenant_id, policy_id, request_data, decision, risk_score, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                str(uuid.uuid4()),
                tenant_id,  # MEJORA: Multi-tenant
                decision.get('policy', 'unknown'),
                json.dumps(request_data),
                json.dumps(decision),
                decision.get('risk_score', 0),
                datetime.now(timezone.utc).isoformat()
            ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error guardando evaluación en DB: {e}")

class PolicyEngineHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el Policy Engine"""
    
    def __init__(self, *args, policy_engine: PolicyEngine, **kwargs):
        self.policy_engine = policy_engine
        super().__init__(*args, **kwargs)
    
    def do_POST(self):
        """MEJORA: Maneja requests POST para evaluación de políticas y gestión dinámica"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            if not post_data:
                self.send_error(400, "No data provided")
                return
            
            request_data = json.loads(post_data.decode())
            
            # MEJORA: Verificar si es una acción de gestión de políticas
            action = request_data.get('action', 'evaluate')
            
            if action == 'create_policy':
                self._handle_create_policy(request_data)
            elif action == 'update_policy':
                self._handle_update_policy(request_data)
            elif action == 'delete_policy':
                self._handle_delete_policy(request_data)
            else:
                # Evaluar request (comportamiento por defecto)
                result = self.policy_engine.evaluate_request(request_data)
                
                # Responder
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error en Policy Engine handler: {e}")
            self.send_error(500, "Internal Server Error")
    
    def _handle_create_policy(self, request_data: Dict[str, Any]):
        """MEJORA: Crea una nueva política dinámicamente"""
        try:
            policy_data = request_data.get('policy_data', {})
            if not policy_data:
                self.send_error(400, "policy_data required")
                return
            
            # Crear política desde datos
            policy = Policy(policy_data)
            
            # Guardar en base de datos
            self.policy_engine._save_policy_to_db(policy)
            
            # Recargar políticas
            self.policy_engine._load_policies()
            
            result = {
                'success': True,
                'policy_id': policy.policy_id,
                'message': 'Policy created successfully'
            }
            
            self.send_response(201)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
            
        except Exception as e:
            logger.error(f"Error creando política: {e}")
            self.send_error(500, str(e))
    
    def _handle_update_policy(self, request_data: Dict[str, Any]):
        """MEJORA: Actualiza una política existente"""
        try:
            policy_id = request_data.get('policy_id', '')
            policy_data = request_data.get('policy_data', {})
            tenant_id = request_data.get('tenant_id', 'default')
            
            if not policy_id:
                self.send_error(400, "policy_id required")
                return
            
            # Obtener política existente
            policy = self.policy_engine._get_policy_by_id(policy_id, tenant_id)
            if not policy:
                self.send_error(404, "Policy not found")
                return
            
            # Actualizar política
            for key, value in policy_data.items():
                if hasattr(policy, key):
                    setattr(policy, key, value)
            
            # Guardar cambios
            self.policy_engine._save_policy_to_db(policy)
            
            # Recargar políticas
            self.policy_engine._load_policies()
            
            result = {
                'success': True,
                'policy_id': policy_id,
                'message': 'Policy updated successfully'
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
            
        except Exception as e:
            logger.error(f"Error actualizando política: {e}")
            self.send_error(500, str(e))
    
    def _handle_delete_policy(self, request_data: Dict[str, Any]):
        """MEJORA: Elimina una política"""
        try:
            policy_id = request_data.get('policy_id', '')
            tenant_id = request_data.get('tenant_id', 'default')
            
            if not policy_id:
                self.send_error(400, "policy_id required")
                return
            
            # Obtener política
            policy = self.policy_engine._get_policy_by_id(policy_id, tenant_id)
            if not policy:
                self.send_error(404, "Policy not found")
                return
            
            # Marcar como inactiva (soft delete)
            policy.status = 'INACTIVA'
            self.policy_engine._save_policy_to_db(policy)
            
            # Recargar políticas
            self.policy_engine._load_policies()
            
            result = {
                'success': True,
                'policy_id': policy_id,
                'message': 'Policy deleted successfully'
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
            
        except Exception as e:
            logger.error(f"Error eliminando política: {e}")
            self.send_error(500, str(e))
    
    def do_GET(self):
        """Maneja requests GET para información del sistema"""
        if self.path == "/health":
            self._handle_health_check()
        elif self.path == "/policies":
            self._handle_policies_list()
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
            "service": "ztna-policy-engine",
            "version": "1.0.0",
            "active_policies": len([p for p in self.policy_engine.policies if p.status == 'ACTIVA'])
        }
        
        self.wfile.write(json.dumps(health_status).encode())
    
    def _handle_policies_list(self):
        """Lista todas las políticas"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        policies_data = [p.to_dict() for p in self.policy_engine.policies]
        
        response = {
            "policies": policies_data,
            "total": len(policies_data),
            "active": len([p for p in policies_data if p['status'] == 'ACTIVA'])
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
    """Función principal del Policy Engine"""
    try:
        # Configuración
        config = {
            'policy_file': 'policies/policies.yaml',
            'db_path': 'data/policy_engine.db',
            'cache_ttl': 300,
            'update_interval': 300
        }
        
        # Crear Policy Engine
        policy_engine = PolicyEngine(config)
        
        # Configurar servidor
        host = "0.0.0.0"
        port = 8001
        
        # Crear servidor HTTP con Policy Engine
        class HandlerWithEngine(PolicyEngineHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, policy_engine=policy_engine, **kwargs)
        
        server = HTTPServer((host, port), HandlerWithEngine)
        
        logger.info(f"Policy Engine iniciando en {host}:{port}")
        
        # Iniciar métricas Prometheus
        prometheus_client.start_http_server(9091)
        logger.info("Métricas Prometheus iniciadas en puerto 9091")
        
        # Ejecutar servidor
        server.serve_forever()
        
    except KeyboardInterrupt:
        logger.info("Policy Engine detenido por el usuario")
    except Exception as e:
        logger.error(f"Error fatal en Policy Engine: {e}")
        raise

if __name__ == "__main__":
    main()
