#!/usr/bin/env python3
"""
IdP Connector - Conector de Proveedor de Identidad ZTNA
Maneja autenticación, autorización y gestión de sesiones
"""

import json
import logging
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Tuple
import hashlib
import uuid
import secrets
from http.server import HTTPServer, BaseHTTPRequestHandler
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge
import bcrypt
import jwt
import pyotp
import qrcode
from io import BytesIO
import base64

# Métricas de Prometheus
AUTH_ATTEMPTS = Counter('ztna_auth_attempts_total', 'Total authentication attempts', ['result'])
AUTH_DURATION = Histogram('ztna_auth_duration_seconds', 'Authentication duration in seconds')
ACTIVE_SESSIONS = Gauge('ztna_active_sessions', 'Number of active sessions')
FAILED_LOGINS = Counter('ztna_failed_logins_total', 'Total failed login attempts', ['user_id'])
SESSION_CREATIONS = Counter('ztna_session_creations_total', 'Total session creations')
SESSION_TERMINATIONS = Counter('ztna_session_terminations_total', 'Total session terminations')

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class User:
    """Clase que representa un usuario del sistema"""
    
    def __init__(self, user_data: Dict[str, Any]):
        self.user_id = user_data.get('user_id', '')
        self.username = user_data.get('username', '')
        self.email = user_data.get('email', '')
        self.full_name = user_data.get('full_name', '')
        self.groups = user_data.get('groups', [])
        self.roles = user_data.get('roles', [])
        self.status = user_data.get('status', 'ACTIVE')
        self.mfa_enabled = user_data.get('mfa_enabled', False)
        self.password_hash = user_data.get('password_hash', '')
        self.created_at = user_data.get('created_at', '')
        self.last_login = user_data.get('last_login', '')
        self.failed_attempts = user_data.get('failed_attempts', 0)
        self.locked_until = user_data.get('locked_until', None)
        self.tenant_id = user_data.get('tenant_id', None)  # MEJORA: Multi-tenant
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el usuario a diccionario"""
        return {
            'user_id': self.user_id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'groups': self.groups,
            'roles': self.roles,
            'status': self.status,
            'mfa_enabled': self.mfa_enabled,
            'created_at': self.created_at,
            'last_login': self.last_login,
            'failed_attempts': self.failed_attempts,
            'tenant_id': getattr(self, 'tenant_id', None)
        }
    
    def is_locked(self) -> bool:
        """Verifica si el usuario está bloqueado"""
        if not self.locked_until:
            return False
        
        try:
            lock_time = datetime.fromisoformat(self.locked_until)
            return datetime.now(timezone.utc) < lock_time
        except:
            return False
    
    def can_authenticate(self) -> bool:
        """Verifica si el usuario puede autenticarse"""
        return (self.status == 'ACTIVE' and 
                not self.is_locked() and 
                self.failed_attempts < 3)  # Reducido a 3

class Session:
    """Clase que representa una sesión de usuario"""
    
    def __init__(self, session_data: Dict[str, Any]):
        self.session_id = session_data.get('session_id', '')
        self.user_id = session_data.get('user_id', '')
        self.created_at = session_data.get('created_at', '')
        self.expires_at = session_data.get('expires_at', '')
        self.last_activity = session_data.get('last_activity', '')
        self.client_ip = session_data.get('client_ip', '')
        self.user_agent = session_data.get('user_agent', '')
        self.is_active = session_data.get('is_active', True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte la sesión a diccionario"""
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'created_at': self.created_at,
            'expires_at': self.expires_at,
            'last_activity': self.last_activity,
            'client_ip': self.client_ip,
            'user_agent': self.user_agent,
            'is_active': self.is_active
        }
    
    def is_expired(self) -> bool:
        """Verifica si la sesión ha expirado"""
        try:
            expiry_time = datetime.fromisoformat(self.expires_at)
            return datetime.now(timezone.utc) > expiry_time
        except:
            return True
    
    def is_valid(self) -> bool:
        """Verifica si la sesión es válida"""
        return self.is_active and not self.is_expired()
    
    def is_idle(self, idle_timeout: int) -> bool:
        """MEJORA: Verifica si la sesión está inactiva"""
        if not self.last_activity:
            return True  # Sin actividad registrada, considerar inactiva
        
        try:
            last_activity_time = datetime.fromisoformat(self.last_activity)
            idle_duration = (datetime.now(timezone.utc) - last_activity_time).total_seconds()
            return idle_duration > idle_timeout
        except:
            return True  # Error al parsear, considerar inactiva

class IdPConnector:
    """Conector principal de proveedor de identidad"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # MEJORA: Tenant por defecto para compatibilidad
        self.default_tenant_id = config.get('default_tenant_id', 'default')
        
        # Inicializar base de datos
        self._init_database()
        
        # Cargar usuarios iniciales
        self._load_default_users()
        
        # MEJORA: Crear tenant por defecto si no existe
        self._ensure_default_tenant()
        
        # Sesiones activas
        self.active_sessions: Dict[str, Session] = {}
        # CORRECCIÓN: Lock para thread-safety en creación de sesiones (Race Condition fix)
        self._session_lock = threading.Lock()
        
        # JWT secret
        self.jwt_secret = config.get('jwt_secret', 'default-secret-change-in-production')
        
        # Configuración de sesiones
        self.session_ttl = config.get('session_ttl', 3600)  # 1 hora por defecto
        self.session_idle_timeout = config.get('session_idle_timeout', 1800)  # MEJORA: 30 minutos de inactividad
        self.max_failed_attempts = config.get('max_failed_attempts', 3)  # Reducido a 3
        self.lockout_duration = config.get('lockout_duration', 900)  # 15 minutos
        self.max_concurrent_sessions = config.get('max_concurrent_sessions', 3)  # Máximo 3 sesiones por usuario
        
        # Rate limiting por IP (mejora de seguridad)
        self.ip_attempts: Dict[str, List[float]] = {}  # IP -> lista de timestamps
        self.ip_lockouts: Dict[str, float] = {}  # IP -> timestamp de desbloqueo
        self.max_attempts_per_ip = 5  # Máximo 5 intentos por IP en ventana
        self.attempt_window = 300  # 5 minutos
        self.ip_lockout_duration = 600  # 10 minutos de bloqueo por IP
        
        # Thread para limpieza de sesiones
        self._start_session_cleanup()
        
        # Thread para limpieza de rate limiting
        self._start_rate_limit_cleanup()
    
    def _init_database(self):
        """Inicializa base de datos SQLite"""
        try:
            self.db_conn = sqlite3.connect(
                self.config.get('db_path', 'data/idp_connector.db'),
                check_same_thread=False
            )
            cursor = self.db_conn.cursor()
            
            # Tabla de usuarios (MEJORA: Multi-tenant)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL DEFAULT 'default',
                    username TEXT NOT NULL,
                    email TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    groups TEXT,
                    roles TEXT,
                    status TEXT DEFAULT 'ACTIVE',
                    mfa_enabled BOOLEAN DEFAULT FALSE,
                    created_at TEXT,
                    last_login TEXT,
                    failed_attempts INTEGER DEFAULT 0,
                    locked_until TEXT,
                    UNIQUE(username, tenant_id),
                    UNIQUE(email, tenant_id)
                )
            ''')
            
            # MEJORA: Agregar columna tenant_id si la tabla ya existe sin ella
            try:
                cursor.execute('ALTER TABLE users ADD COLUMN tenant_id TEXT DEFAULT "default"')
                self.db_conn.commit()
            except sqlite3.OperationalError:
                # La columna ya existe o la tabla no existe, continuar
                pass
            
            # Tabla de sesiones (MEJORA: Autenticación continua y Multi-tenant)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    tenant_id TEXT NOT NULL DEFAULT 'default',
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    last_activity TEXT NOT NULL,
                    last_reauth TEXT,
                    client_ip TEXT,
                    user_agent TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    metadata TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # MEJORA: Agregar columna tenant_id a sesiones si la tabla ya existe sin ella
            try:
                cursor.execute('ALTER TABLE sessions ADD COLUMN tenant_id TEXT DEFAULT "default"')
                self.db_conn.commit()
            except sqlite3.OperationalError:
                # La columna ya existe o la tabla no existe, continuar
                pass
            
            # Tabla de intentos de autenticación
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS auth_attempts (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    timestamp TEXT NOT NULL,
                    client_ip TEXT,
                    user_agent TEXT,
                    success BOOLEAN NOT NULL,
                    failure_reason TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            self.db_conn.commit()
            logger.info("Base de datos del IdP Connector inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def _ensure_default_tenant(self):
        """MEJORA: Crea el tenant por defecto si no existe"""
        try:
            cursor = self.db_conn.cursor()
            # Verificar si existe tabla de tenants
            cursor.execute('''
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='tenants'
            ''')
            if not cursor.fetchone():
                # Crear tabla de tenants si no existe
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS tenants (
                        tenant_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        status TEXT DEFAULT 'ACTIVE'
                    )
                ''')
            
            # Verificar si el tenant por defecto existe
            cursor.execute('''
                SELECT tenant_id FROM tenants WHERE tenant_id = ?
            ''', (self.default_tenant_id,))
            
            if not cursor.fetchone():
                # Crear tenant por defecto
                cursor.execute('''
                    INSERT INTO tenants (tenant_id, name, created_at, status)
                    VALUES (?, ?, ?, ?)
                ''', (
                    self.default_tenant_id,
                    'Default Tenant',
                    datetime.now(timezone.utc).isoformat(),
                    'ACTIVE'
                ))
                self.db_conn.commit()
                logger.info(f"Tenant por defecto '{self.default_tenant_id}' creado")
        except Exception as e:
            logger.warning(f"No se pudo crear tenant por defecto: {e}")
            # No es crítico, continuar sin tenant
    
    def _load_default_users(self):
        """Carga usuarios por defecto para testing"""
        default_users = [
            {
                'user_id': 'admin-001',
                'username': 'admin',
                'email': 'admin@company.com',
                'full_name': 'Administrador del Sistema',
                'password': 'admin123',
                'groups': ['administracion', 'sistemas'],
                'roles': ['admin', 'supervisor'],
                'mfa_enabled': True
            },
            {
                'user_id': 'contador-001',
                'username': 'contador1',
                'email': 'juan.perez@company.com',
                'full_name': 'Juan Pérez',
                'password': 'cont123',
                'groups': ['contabilidad', 'finanzas'],
                'roles': ['contador', 'analista']
            },
            {
                'user_id': 'rrhh-001',
                'username': 'rrhh1',
                'email': 'carlos.lopez@company.com',
                'full_name': 'Carlos López',
                'password': 'rrhh123',
                'groups': ['rrhh', 'administracion'],
                'roles': ['rrhh', 'supervisor']
            }
        ]
        
        for user_data in default_users:
            self._create_user(user_data)
        
        logger.info(f"Cargados {len(default_users)} usuarios por defecto")
    
    def _create_user(self, user_data: Dict[str, Any]):
        """Crea un nuevo usuario en la base de datos"""
        try:
            cursor = self.db_conn.cursor()
            
            # Verificar si el usuario ya existe (MEJORA: Multi-tenant)
            tenant_id = user_data.get('tenant_id', self.default_tenant_id)
            cursor.execute('SELECT user_id FROM users WHERE username = ? AND tenant_id = ?', (user_data['username'], tenant_id))
            if cursor.fetchone():
                return  # Usuario ya existe
            
            # Hash de contraseña
            password_hash = bcrypt.hashpw(
                user_data['password'].encode('utf-8'),
                bcrypt.gensalt()
            ).decode('utf-8')
            
            # Crear usuario (MEJORA: Multi-tenant)
            tenant_id = user_data.get('tenant_id', self.default_tenant_id)
            cursor.execute('''
                INSERT INTO users 
                (user_id, tenant_id, username, email, full_name, password_hash, groups, roles, 
                 status, mfa_enabled, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_data['user_id'],
                tenant_id,
                user_data['username'],
                user_data['email'],
                user_data['full_name'],
                password_hash,
                json.dumps(user_data['groups']),
                json.dumps(user_data['roles']),
                'ACTIVE',
                user_data.get('mfa_enabled', False),
                datetime.now(timezone.utc).isoformat()
            ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error creando usuario {user_data['username']}: {e}")
    
    def _check_ip_rate_limit(self, client_ip: str) -> Tuple[bool, Optional[str]]:
        """Verifica rate limiting por IP. Retorna (permitido, razón)"""
        if not client_ip:
            return True, None
        
        now = time.time()
        
        # Verificar si la IP está bloqueada
        if client_ip in self.ip_lockouts:
            unlock_time = self.ip_lockouts[client_ip]
            if now < unlock_time:
                remaining = int(unlock_time - now)
                return False, f"IP bloqueada. Intente nuevamente en {remaining} segundos"
            else:
                # Desbloquear
                del self.ip_lockouts[client_ip]
        
        # Limpiar intentos antiguos
        if client_ip in self.ip_attempts:
            self.ip_attempts[client_ip] = [
                ts for ts in self.ip_attempts[client_ip]
                if now - ts < self.attempt_window
            ]
        else:
            self.ip_attempts[client_ip] = []
        
        # Verificar número de intentos
        attempts = len(self.ip_attempts[client_ip])
        if attempts >= self.max_attempts_per_ip:
            # Bloquear IP
            self.ip_lockouts[client_ip] = now + self.ip_lockout_duration
            logger.warning(f"IP {client_ip} bloqueada por demasiados intentos fallidos")
            return False, f"Demasiados intentos fallidos. IP bloqueada por {self.ip_lockout_duration} segundos"
        
        # Registrar intento
        self.ip_attempts[client_ip].append(now)
        return True, None
    
    def _start_rate_limit_cleanup(self):
        """Inicia thread para limpiar rate limiting antiguo"""
        def cleanup():
            while True:
                try:
                    time.sleep(60)  # Limpiar cada minuto
                    now = time.time()
                    
                    # Limpiar IPs desbloqueadas
                    expired_ips = [
                        ip for ip, unlock_time in self.ip_lockouts.items()
                        if now >= unlock_time
                    ]
                    for ip in expired_ips:
                        del self.ip_lockouts[ip]
                    
                    # Limpiar intentos antiguos
                    for ip in list(self.ip_attempts.keys()):
                        self.ip_attempts[ip] = [
                            ts for ts in self.ip_attempts[ip]
                            if now - ts < self.attempt_window
                        ]
                        if not self.ip_attempts[ip]:
                            del self.ip_attempts[ip]
                except Exception as e:
                    logger.error(f"Error en limpieza de rate limiting: {e}")
        
        thread = threading.Thread(target=cleanup, daemon=True)
        thread.start()
    
    def authenticate_user(self, username: str, password: str, client_ip: str = '', 
                         user_agent: str = '', tenant_id: Optional[str] = None,
                         mfa_code: Optional[str] = None) -> Dict[str, Any]:
        """Autentica un usuario con soporte MFA y multi-tenant"""
        start_time = time.time()
        
        # Verificar rate limiting por IP PRIMERO
        if client_ip:
            allowed, reason = self._check_ip_rate_limit(client_ip)
            if not allowed:
                AUTH_ATTEMPTS.labels(result='blocked').inc()
                return {
                    'success': False,
                    'reason': reason or 'Rate limit excedido'
                }
        
        try:
            # Buscar usuario (MEJORA: Multi-tenant)
            effective_tenant_id = tenant_id or self.default_tenant_id
            cursor = self.db_conn.cursor()
            cursor.execute('''
                SELECT * FROM users WHERE username = ? AND tenant_id = ?
            ''', (username, effective_tenant_id))
            
            user_row = cursor.fetchone()
            # CORRECCIÓN: Mensaje genérico para prevenir username enumeration (Advanced Auth Bypass fix)
            if not user_row:
                # Usar mismo mensaje que contraseña incorrecta para no revelar si usuario existe
                self._log_auth_attempt(None, client_ip, user_agent, False, "Credenciales inválidas")
                AUTH_ATTEMPTS.labels(result='failed').inc()
                return {
                    'success': False,
                    'reason': 'Credenciales inválidas'  # Mensaje genérico
                }
            
            # Crear objeto usuario
            user = User({
                'user_id': user_row[0],
                'username': user_row[1],
                'email': user_row[2],
                'full_name': user_row[3],
                'password_hash': user_row[4],
                'groups': json.loads(user_row[5] or '[]'),
                'roles': json.loads(user_row[6] or '[]'),
                'status': user_row[7],
                'mfa_enabled': user_row[8],
                'created_at': user_row[9],
                'last_login': user_row[10],
                'failed_attempts': user_row[11],
                'locked_until': user_row[12]
            })
            
            # Verificar si el usuario puede autenticarse
            if not user.can_authenticate():
                reason = "Usuario bloqueado" if user.is_locked() else "Usuario inactivo"
                self._log_auth_attempt(user.user_id, client_ip, user_agent, False, reason)
                AUTH_ATTEMPTS.labels(result='failed').inc()
                return {
                    'success': False,
                    'reason': reason
                }
            
            # Verificar contraseña
            if not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
                self._handle_failed_login(user, client_ip, user_agent)
                # Bloquear IP si hay muchos intentos fallidos
                if client_ip and client_ip in self.ip_attempts:
                    attempts = len(self.ip_attempts[client_ip])
                    if attempts >= 3:  # Bloquear después de 3 intentos fallidos
                        self.ip_lockouts[client_ip] = time.time() + self.ip_lockout_duration
                        logger.warning(f"IP {client_ip} bloqueada después de {attempts} intentos fallidos")
                return {
                    'success': False,
                    'reason': 'Credenciales inválidas'
                }
            
            # MEJORA: Verificar MFA si está habilitado
            if user.mfa_enabled:
                if not mfa_code:
                    # Requerir código MFA
                    return {
                        'success': False,
                        'reason': 'MFA required',
                        'mfa_required': True
                    }
                
                # Verificar código MFA
                if not self._verify_mfa_code(user.user_id, mfa_code):
                    self._handle_failed_login(user, client_ip, user_agent)
                    return {
                        'success': False,
                        'reason': 'Invalid MFA code'
                    }
            
            # Autenticación exitosa
            self._handle_successful_login(user, client_ip, user_agent)
            
            # Crear sesión (puede lanzar excepción si límite alcanzado)
            try:
                session = self._create_session(user, client_ip, user_agent)
            except Exception as e:
                if "Límite de sesiones concurrentes alcanzado" in str(e):
                    AUTH_ATTEMPTS.labels(result='failed').inc()
                    return {
                        'success': False,
                        'reason': 'Límite de sesiones concurrentes alcanzado. Por favor, cierre sesiones anteriores.'
                    }
                else:
                    raise
            
            # Generar JWT y refresh token (MEJORA: Refresh tokens)
            jwt_token = self._generate_jwt(user, session)
            refresh_token = self._generate_refresh_token(user, session)
            
            duration = time.time() - start_time
            AUTH_DURATION.observe(duration)
            AUTH_ATTEMPTS.labels(result='success').inc()
            
            return {
                'success': True,
                'user': user.to_dict(),
                'session_id': session.session_id,
                'jwt_token': jwt_token,
                'refresh_token': refresh_token,  # MEJORA: Refresh token
                'expires_at': session.expires_at,
                'refresh_expires_at': (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()  # 7 días
            }
            
        except Exception as e:
            logger.error(f"Error en autenticación: {e}")
            AUTH_ATTEMPTS.labels(result='failed').inc()
            return {
                'success': False,
                'reason': 'Error interno del sistema'
            }
    
    def _handle_failed_login(self, user: User, client_ip: str, user_agent: str):
        """Maneja un intento fallido de login"""
        try:
            cursor = self.db_conn.cursor()
            
            # Incrementar contador de intentos fallidos
            new_failed_attempts = user.failed_attempts + 1
            
            if new_failed_attempts >= self.max_failed_attempts:
                # Bloquear usuario
                lockout_until = datetime.now(timezone.utc) + timedelta(seconds=self.lockout_duration)
                cursor.execute('''
                    UPDATE users 
                    SET failed_attempts = ?, locked_until = ?
                    WHERE user_id = ?
                ''', (new_failed_attempts, lockout_until.isoformat(), user.user_id))
                
                logger.warning(f"Usuario {user.username} bloqueado por {self.lockout_duration} segundos")
            else:
                cursor.execute('''
                    UPDATE users 
                    SET failed_attempts = ?
                    WHERE user_id = ?
                ''', (new_failed_attempts, user.user_id))
            
            self.db_conn.commit()
            
            # Log del intento fallido
            self._log_auth_attempt(user.user_id, client_ip, user_agent, False, "Contraseña incorrecta")
            
            FAILED_LOGINS.labels(user_id=user.user_id).inc()
            
        except Exception as e:
            logger.error(f"Error manejando login fallido: {e}")
    
    def _handle_successful_login(self, user: User, client_ip: str, user_agent: str):
        """Maneja un login exitoso"""
        try:
            cursor = self.db_conn.cursor()
            
            # Resetear contador de intentos fallidos
            cursor.execute('''
                UPDATE users 
                SET failed_attempts = 0, locked_until = NULL, last_login = ?
                WHERE user_id = ?
            ''', (datetime.now(timezone.utc).isoformat(), user.user_id))
            
            self.db_conn.commit()
            
            # Log del intento exitoso
            self._log_auth_attempt(user.user_id, client_ip, user_agent, True, "Login exitoso")
            
        except Exception as e:
            logger.error(f"Error manejando login exitoso: {e}")
    
    def _create_session(self, user: User, client_ip: str, user_agent: str) -> Session:
        """Crea una nueva sesión para el usuario"""
        # CORRECCIÓN COMPLETA: Limitar sesiones concurrentes con thread-safety estricto (Race Condition fix)
        with self._session_lock:
            # Verificar sesiones existentes del usuario
            user_sessions = [s for s in self.active_sessions.values() 
                            if s.user_id == user.user_id and s.is_valid()]
            
            # Si ya hay 3 sesiones, invalidar la más antigua ANTES de crear la nueva
            if len(user_sessions) >= self.max_concurrent_sessions:
                oldest_session = min(user_sessions, key=lambda s: s.created_at)
                logger.info(f"Límite de sesiones alcanzado para {user.username}. Invalidando sesión más antigua.")
                self._terminate_session(oldest_session.session_id)
                # Actualizar lista después de terminar sesión
                user_sessions = [s for s in self.active_sessions.values() 
                                if s.user_id == user.user_id and s.is_valid()]
            
            # Verificar nuevamente después de limpiar (doble verificación)
            if len(user_sessions) >= self.max_concurrent_sessions:
                # Si aún hay 3, rechazar la creación de nueva sesión
                logger.warning(f"No se puede crear nueva sesión para {user.username}: límite alcanzado")
                raise Exception("Límite de sesiones concurrentes alcanzado")
            
            # Crear nueva sesión
            session_id = str(uuid.uuid4())
            created_at = datetime.now(timezone.utc)
            expires_at = created_at + timedelta(seconds=self.session_ttl)
            
            # MEJORA: Inicializar metadata con información de dispositivo y IP
            session_metadata = {
                'original_ip': client_ip,
                'original_user_agent': user_agent,
                'created_at': created_at.isoformat()
            }
            
            session = Session({
                'session_id': session_id,
                'user_id': user.user_id,
                'created_at': created_at.isoformat(),
                'expires_at': expires_at.isoformat(),
                'last_activity': created_at.isoformat(),
                'client_ip': client_ip,
                'user_agent': user_agent,
                'is_active': True,
                'last_reauth': created_at.isoformat(),  # AUTENTICACIÓN CONTINUA
                'metadata': session_metadata
            })
            
            # Guardar en base de datos
            try:
                cursor = self.db_conn.cursor()
                cursor.execute('''
                    INSERT INTO sessions 
                    (session_id, user_id, created_at, expires_at, last_activity, last_reauth, client_ip, user_agent, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    user.user_id,
                    created_at.isoformat(),
                    expires_at.isoformat(),
                    created_at.isoformat(),
                    created_at.isoformat(),  # last_reauth inicial
                    client_ip,
                    user_agent,
                    json.dumps(session.metadata)
                ))
                
                self.db_conn.commit()
                
            except Exception as e:
                logger.error(f"Error guardando sesión en DB: {e}")
                raise
            
            # Agregar a sesiones activas DENTRO del lock
            self.active_sessions[session_id] = session
            
            # Actualizar métricas
            ACTIVE_SESSIONS.inc()
            SESSION_CREATIONS.inc()
            
            return session
    
    def _generate_jwt(self, user: User, session: Session) -> str:
        """Genera token JWT para la sesión"""
        payload = {
            'user_id': user.user_id,
            'username': user.username,
            'groups': user.groups,
            'roles': user.roles,
            'session_id': session.session_id,
            'tenant_id': getattr(user, 'tenant_id', self.default_tenant_id),  # MEJORA: Multi-tenant
            'exp': int(time.time()) + self.session_ttl,
            'iat': int(time.time()),
            'type': 'access'  # MEJORA: Tipo de token
        }
        
        # CORRECCIÓN: Usar algoritmo explícito y seguro
        return jwt.encode(payload, self.jwt_secret, algorithm='HS256')
    
    def _generate_refresh_token(self, user: User, session: Session) -> str:
        """MEJORA: Genera refresh token para renovar sesiones"""
        token_id = str(uuid.uuid4())
        refresh_token = secrets.token_urlsafe(32)  # Token seguro de 32 bytes
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        
        # Refresh token válido por 7 días
        created_at = datetime.now(timezone.utc)
        expires_at = created_at + timedelta(days=7)
        
        # Guardar en base de datos
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                INSERT INTO refresh_tokens 
                (token_id, user_id, session_id, token_hash, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                token_id,
                user.user_id,
                session.session_id,
                token_hash,
                created_at.isoformat(),
                expires_at.isoformat()
            ))
            self.db_conn.commit()
        except Exception as e:
            logger.error(f"Error guardando refresh token: {e}")
            raise
        
        return refresh_token
    
    def _verify_mfa_code(self, user_id: str, mfa_code: str) -> bool:
        """MEJORA: Verifica código MFA TOTP o backup code"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('SELECT secret, backup_codes, enabled FROM mfa_secrets WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            
            if not row or not row[2]:  # No hay secret o MFA no habilitado
                return False
            
            secret = row[0]
            backup_codes_str = row[1]
            
            # MEJORA: Verificar si es un backup code primero
            if backup_codes_str:
                try:
                    backup_codes = json.loads(backup_codes_str)
                    if mfa_code in backup_codes:
                        # Backup code válido - removerlo (solo se puede usar una vez)
                        backup_codes.remove(mfa_code)
                        cursor.execute('''
                            UPDATE mfa_secrets 
                            SET backup_codes = ?, last_used = ?
                            WHERE user_id = ?
                        ''', (json.dumps(backup_codes), datetime.now(timezone.utc).isoformat(), user_id))
                        self.db_conn.commit()
                        logger.info(f"Backup code usado para usuario {user_id}")
                        return True
                except (json.JSONDecodeError, ValueError):
                    pass  # No es un backup code válido, continuar con TOTP
            
            # Verificar código TOTP
            totp = pyotp.TOTP(secret)
            
            # Verificar código (permite ventana de ±1 período para sincronización)
            is_valid = totp.verify(mfa_code, valid_window=1)
            
            if is_valid:
                # Actualizar último uso
                cursor.execute('''
                    UPDATE mfa_secrets 
                    SET last_used = ?
                    WHERE user_id = ?
                ''', (datetime.now(timezone.utc).isoformat(), user_id))
                self.db_conn.commit()
            
            return is_valid
        except Exception as e:
            logger.error(f"Error verificando MFA: {e}")
            return False
    
    def setup_mfa(self, user_id: str) -> Dict[str, Any]:
        """MEJORA: Configura MFA para un usuario"""
        try:
            # Generar secret TOTP
            secret = pyotp.random_base32()
            
            # Crear objeto TOTP
            totp = pyotp.TOTP(secret)
            
            # Generar QR code
            provisioning_uri = totp.provisioning_uri(
                name=user_id,
                issuer_name="ZTNA System"
            )
            
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(provisioning_uri)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            # Generar backup codes
            backup_codes = [secrets.token_hex(4) for _ in range(10)]
            
            # Guardar en base de datos
            cursor = self.db_conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO mfa_secrets 
                (user_id, secret, backup_codes, enabled, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                user_id,
                secret,
                json.dumps(backup_codes),
                False,  # No habilitado hasta que usuario confirme
                datetime.now(timezone.utc).isoformat()
            ))
            self.db_conn.commit()
            
            return {
                'success': True,
                'secret': secret,
                'qr_code': f"data:image/png;base64,{qr_code_base64}",
                'backup_codes': backup_codes,
                'provisioning_uri': provisioning_uri
            }
        except Exception as e:
            logger.error(f"Error configurando MFA: {e}")
            return {'success': False, 'error': str(e)}
    
    def enable_mfa(self, user_id: str, verification_code: str) -> Dict[str, Any]:
        """MEJORA: Habilita MFA después de verificar código"""
        try:
            if not self._verify_mfa_code(user_id, verification_code):
                return {'success': False, 'reason': 'Invalid verification code'}
            
            # Habilitar MFA
            cursor = self.db_conn.cursor()
            cursor.execute('''
                UPDATE mfa_secrets SET enabled = TRUE WHERE user_id = ?
            ''', (user_id,))
            cursor.execute('''
                UPDATE users SET mfa_enabled = TRUE WHERE user_id = ?
            ''', (user_id,))
            self.db_conn.commit()
            
            return {'success': True}
        except Exception as e:
            logger.error(f"Error habilitando MFA: {e}")
            return {'success': False, 'error': str(e)}
    
    def regenerate_backup_codes(self, user_id: str) -> Dict[str, Any]:
        """MEJORA: Regenera backup codes para MFA"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('SELECT enabled FROM mfa_secrets WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            
            if not row:
                return {'success': False, 'reason': 'MFA not configured for user'}
            
            # Generar nuevos backup codes
            backup_codes = [secrets.token_hex(4) for _ in range(10)]
            
            cursor.execute('''
                UPDATE mfa_secrets 
                SET backup_codes = ?
                WHERE user_id = ?
            ''', (json.dumps(backup_codes), user_id))
            self.db_conn.commit()
            
            logger.info(f"Backup codes regenerados para usuario {user_id}")
            return {
                'success': True,
                'backup_codes': backup_codes,
                'message': 'Backup codes regenerated. Save them securely.'
            }
        except Exception as e:
            logger.error(f"Error regenerando backup codes: {e}")
            return {'success': False, 'error': str(e)}
    
    def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """MEJORA: Renueva access token usando refresh token"""
        try:
            token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            
            cursor = self.db_conn.cursor()
            cursor.execute('''
                SELECT token_id, user_id, session_id, expires_at, revoked
                FROM refresh_tokens
                WHERE token_hash = ?
            ''', (token_hash,))
            
            row = cursor.fetchone()
            if not row:
                return {'success': False, 'reason': 'Invalid refresh token'}
            
            token_id, user_id, session_id, expires_at_str, revoked = row
            
            if revoked:
                return {'success': False, 'reason': 'Refresh token revoked'}
            
            # Verificar expiración
            expires_at = datetime.fromisoformat(expires_at_str)
            if datetime.now(timezone.utc) > expires_at:
                return {'success': False, 'reason': 'Refresh token expired'}
            
            # Obtener usuario y sesión
            user = self.get_user_info(user_id)
            if not user:
                return {'success': False, 'reason': 'User not found'}
            
            session = self.active_sessions.get(session_id)
            if not session or not session.is_valid():
                return {'success': False, 'reason': 'Session invalid'}
            
            # MEJORA: Rotación de refresh token (opcional - solo si está habilitada)
            rotate_refresh_token = os.environ.get('ROTATE_REFRESH_TOKENS', 'false').lower() == 'true'
            new_refresh_token = None
            
            if rotate_refresh_token:
                # Revocar el refresh token actual
                cursor.execute('''
                    UPDATE refresh_tokens 
                    SET revoked = TRUE, revoked_at = ?
                    WHERE token_hash = ?
                ''', (datetime.now(timezone.utc).isoformat(), token_hash))
                
                # Generar nuevo refresh token
                new_refresh_token = self._generate_refresh_token(user, session)
                logger.info(f"Refresh token rotado para usuario {user_id}")
            
            # Generar nuevo access token
            new_jwt = self._generate_jwt(User(user), session)
            
            result = {
                'success': True,
                'jwt_token': new_jwt,
                'expires_at': session.expires_at
            }
            
            # MEJORA: Incluir nuevo refresh token si se rotó
            if new_refresh_token:
                result['refresh_token'] = new_refresh_token
                result['refresh_token_rotated'] = True
            
            return result
        except Exception as e:
            logger.error(f"Error refrescando token: {e}")
            return {'success': False, 'error': str(e)}
    
    def revoke_refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """MEJORA: Revoca un refresh token"""
        try:
            token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
            
            cursor = self.db_conn.cursor()
            cursor.execute('''
                UPDATE refresh_tokens 
                SET revoked = TRUE, revoked_at = ?
                WHERE token_hash = ? AND revoked = FALSE
            ''', (datetime.now(timezone.utc).isoformat(), token_hash))
            
            self.db_conn.commit()
            
            if cursor.rowcount > 0:
                logger.info(f"Refresh token revocado (hash: {token_hash[:8]}...)")
                return {'success': True, 'message': 'Refresh token revoked'}
            else:
                return {'success': False, 'reason': 'Token not found or already revoked'}
        except Exception as e:
            logger.error(f"Error revocando refresh token: {e}")
            return {'success': False, 'error': str(e)}
    
    def revoke_all_user_refresh_tokens(self, user_id: str) -> Dict[str, Any]:
        """MEJORA: Revoca todos los refresh tokens de un usuario"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                UPDATE refresh_tokens 
                SET revoked = TRUE, revoked_at = ?
                WHERE user_id = ? AND revoked = FALSE
            ''', (datetime.now(timezone.utc).isoformat(), user_id))
            
            revoked_count = cursor.rowcount
            self.db_conn.commit()
            
            logger.info(f"Revocados {revoked_count} refresh tokens para usuario {user_id}")
            return {
                'success': True,
                'revoked_count': revoked_count,
                'message': f'{revoked_count} refresh tokens revoked'
            }
        except Exception as e:
            logger.error(f"Error revocando refresh tokens de usuario: {e}")
            return {'success': False, 'error': str(e)}
    
    def _cleanup_expired_refresh_tokens(self):
        """MEJORA: Limpia refresh tokens expirados"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                DELETE FROM refresh_tokens 
                WHERE expires_at < ? OR (revoked = TRUE AND revoked_at < ?)
            ''', (
                datetime.now(timezone.utc).isoformat(),
                (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()  # Limpiar revocados después de 30 días
            ))
            
            deleted_count = cursor.rowcount
            self.db_conn.commit()
            
            if deleted_count > 0:
                logger.info(f"Limpiados {deleted_count} refresh tokens expirados/revocados")
        except Exception as e:
            logger.error(f"Error limpiando refresh tokens: {e}")
    
    def _start_refresh_token_cleanup(self):
        """MEJORA: Inicia thread de limpieza de refresh tokens"""
        def cleanup_loop():
            while True:
                try:
                    time.sleep(3600)  # Verificar cada hora
                    self._cleanup_expired_refresh_tokens()
                except Exception as e:
                    logger.error(f"Error en limpieza de refresh tokens: {e}")
        
        thread = threading.Thread(target=cleanup_loop, daemon=True)
        thread.start()
        logger.info("Limpieza automática de refresh tokens iniciada")
    
    def _validate_jwt(self, token: str) -> Optional[Dict[str, Any]]:
        """Valida un token JWT de forma segura"""
        try:
            # CORRECCIÓN: Validar algoritmo explícitamente (Advanced JWT fix)
            # Rechazar tokens sin algoritmo o con algoritmo "none"
            decoded = jwt.decode(
                token,
                self.jwt_secret,
                algorithms=['HS256'],  # Solo aceptar HS256
                options={
                    'verify_signature': True,
                    'verify_exp': True,
                    'verify_iat': True,
                    'require': ['exp', 'iat']  # Requerir claims esenciales
                }
            )
            return decoded
        except jwt.InvalidAlgorithmError:
            logger.warning("Token JWT con algoritmo inválido rechazado")
            return None
        except jwt.DecodeError:
            logger.warning("Token JWT inválido rechazado")
            return None
        except jwt.ExpiredSignatureError:
            logger.warning("Token JWT expirado")
            return None
        except Exception as e:
            logger.error(f"Error validando JWT: {e}")
            return None
    
    def validate_session(self, session_id: str, force_reauth: bool = False) -> Optional[Session]:
        """Valida una sesión existente con autenticación continua"""
        if session_id not in self.active_sessions:
            return None
        
        session = self.active_sessions[session_id]
        
        if not session.is_valid():
            # Sesión expirada o inválida
            self._terminate_session(session_id)
            return None
        
        # MEJORA: Verificar inactividad
        if session.is_idle(self.session_idle_timeout):
            logger.info(f"Sesión {session_id[:8]}... terminada por inactividad")
            self._terminate_session(session_id)
            return None
        
        # AUTENTICACIÓN CONTINUA: Revalidar cada 15 minutos o si force_reauth
        last_reauth = getattr(session, 'last_reauth', None)
        if last_reauth:
            last_reauth_time = datetime.fromisoformat(last_reauth).timestamp()
        else:
            last_reauth_time = 0
        
        current_time = datetime.now(timezone.utc).timestamp()
        reauth_interval = 900  # 15 minutos
        
        if force_reauth or (current_time - last_reauth_time > reauth_interval):
            # Revalidar identidad, contexto y postura
            if not self._revalidate_session_context(session):
                logger.warning(f"Sesión {session_id} revocada por fallo en revalidación continua")
                self._terminate_session(session_id)
                return None
            
            # Actualizar timestamp de última revalidación
            session.last_reauth = datetime.now(timezone.utc).isoformat()
            if not hasattr(session, 'metadata'):
                session.metadata = {}
            session.metadata['last_reauth'] = session.last_reauth
        
        # Actualizar última actividad
        session.last_activity = datetime.now(timezone.utc).isoformat()
        
        # Actualizar en base de datos
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                UPDATE sessions 
                SET last_activity = ?
                WHERE session_id = ?
            ''', (session.last_activity, session_id))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error actualizando sesión: {e}")
        
        return session
    
    def _revalidate_session_context(self, session: Session) -> bool:
        """Revalida el contexto de una sesión (autenticación continua) - MEJORA: Posture check continuo"""
        try:
            # Verificar que el usuario sigue activo
            user = self.get_user_info(session.user_id)
            if not user or user.get('status') != 'ACTIVE':
                return False
            
            # MEJORA: Verificar que la IP no ha cambiado de forma sospechosa con geolocalización
            current_ip = getattr(session, 'client_ip', '')
            if current_ip and hasattr(session, 'metadata') and session.metadata:
                original_ip = session.metadata.get('original_ip', '')
                original_country = session.metadata.get('original_country', '')
                original_city = session.metadata.get('original_city', '')
                
                if original_ip and current_ip != original_ip:
                    # MEJORA: Obtener geolocalización actual
                    try:
                        import requests
                        # En producción, usar servicio de geolocalización real
                        # Por ahora, obtener del contexto si está disponible
                        current_country = session.metadata.get('current_country', '')
                        current_city = session.metadata.get('current_city', '')
                        
                        # Si cambió de país en muy poco tiempo, es sospechoso
                        if original_country and current_country and original_country != current_country:
                            last_reauth_time = datetime.fromisoformat(session.last_reauth).timestamp() if hasattr(session, 'last_reauth') and session.last_reauth else 0
                            time_diff_hours = (datetime.now(timezone.utc).timestamp() - last_reauth_time) / 3600
                            
                            if time_diff_hours < 1.0:  # Cambio de país en menos de 1 hora
                                logger.error(f"ALERTA: Cambio de país sospechoso para sesión {session.session_id[:8]}...: {original_country} -> {current_country} en {time_diff_hours:.2f}h")
                                # En producción, podría revocar la sesión o requerir reautenticación
                                return False  # Revocar sesión por cambio sospechoso de contexto
                        
                        logger.warning(f"Cambio de IP detectado para sesión {session.session_id[:8]}...: {original_ip} -> {current_ip}")
                    except Exception as e:
                        logger.warning(f"Error verificando cambio de contexto: {e}")
            
            # MEJORA: Verificar postura del dispositivo continuamente
            device_id = None
            if hasattr(session, 'metadata') and session.metadata:
                device_id = session.metadata.get('device_id')
            
            if device_id:
                # Verificar postura del dispositivo con Device Registry
                try:
                    import requests
                    device_response = requests.get(
                        f'http://localhost:8006/device/{device_id}',  # CORRECCIÓN: Puerto correcto
                        timeout=1.0
                    )
                    if device_response.status_code == 200:
                        device_data = device_response.json()  # Device Registry devuelve directamente el diccionario
                        
                        # Verificar que el dispositivo sigue siendo confiable
                        trust_level = device_data.get('trust_level', 'UNKNOWN')
                        status = device_data.get('status', 'INACTIVE')
                        
                        # Actualizar last_seen del dispositivo
                        try:
                            requests.post(
                                'http://localhost:8006',
                                json={
                                    'action': 'update',
                                    'device_id': device_id,
                                    'device_data': {'last_seen': datetime.now(timezone.utc).isoformat()}
                                },
                                timeout=0.5
                            )
                        except:
                            pass  # No bloquear si falla
                        
                        if status != 'ACTIVE':
                            logger.warning(f"Dispositivo {device_id} no está activo: {status}")
                            return False
                        
                        if trust_level in ['UNTRUSTED', 'BLOCKED']:
                            logger.warning(f"Dispositivo {device_id} tiene nivel de confianza bajo: {trust_level}")
                            return False
                        
                        # Verificar requisitos de seguridad del dispositivo
                        edr_active = device_data.get('edr_active', False)
                        disk_encrypted = device_data.get('disk_encrypted', False)
                        antivirus_updated = device_data.get('antivirus_updated', False)
                        patch_level_days = device_data.get('patch_level_days', 999)
                        
                        # Si el dispositivo ha empeorado su postura, requerir reautenticación
                        if not edr_active or not disk_encrypted or not antivirus_updated or patch_level_days > 30:
                            logger.warning(f"Postura de dispositivo {device_id} degradada - requerir reautenticación")
                            # En producción, podría requerir MFA adicional o bloquear acceso
                            # Por ahora, solo logueamos la advertencia
                        
                        # Actualizar metadata de sesión con última verificación de postura
                        if not hasattr(session, 'metadata'):
                            session.metadata = {}
                        session.metadata['last_posture_check'] = datetime.now(timezone.utc).isoformat()
                        session.metadata['device_posture'] = {
                            'trust_level': trust_level,
                            'edr_active': edr_active,
                            'disk_encrypted': disk_encrypted,
                            'antivirus_updated': antivirus_updated,
                            'patch_level_days': patch_level_days
                        }
                except Exception as e:
                    logger.warning(f"Error verificando postura de dispositivo: {e}")
                    # Si no se puede verificar, permitir continuar pero loguear
                    # En producción, podría ser más estricto
            
            return True
        except Exception as e:
            logger.error(f"Error revalidando contexto de sesión: {e}")
            return False
    
    def _terminate_session(self, session_id: str):
        """Termina una sesión"""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            
            # Marcar como inactiva en base de datos
            try:
                cursor = self.db_conn.cursor()
                cursor.execute('''
                    UPDATE sessions 
                    SET is_active = FALSE
                    WHERE session_id = ?
                ''', (session_id,))
                
                self.db_conn.commit()
                
            except Exception as e:
                logger.error(f"Error terminando sesión en DB: {e}")
            
            # Remover de sesiones activas
            del self.active_sessions[session_id]
            
            # Actualizar métricas
            ACTIVE_SESSIONS.dec()
            SESSION_TERMINATIONS.inc()
    
    def _log_auth_attempt(self, user_id: Optional[str], client_ip: str, user_agent: str, 
                          success: bool, reason: str = ""):
        """Registra un intento de autenticación"""
        try:
            cursor = self.db_conn.cursor()
            
            cursor.execute('''
                INSERT INTO auth_attempts 
                (id, user_id, timestamp, client_ip, user_agent, success, failure_reason)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                str(uuid.uuid4()),
                user_id,
                datetime.now(timezone.utc).isoformat(),
                client_ip,
                user_agent,
                success,
                reason if not success else ""
            ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error registrando intento de autenticación: {e}")
    
    def _start_session_cleanup(self):
        """Inicia thread de limpieza de sesiones"""
        def cleanup_loop():
            while True:
                try:
                    time.sleep(60)  # Verificar cada minuto
                    self._cleanup_expired_sessions()
                except Exception as e:
                    logger.error(f"Error en limpieza de sesiones: {e}")
        
        cleanup_thread = threading.Thread(target=cleanup_loop, daemon=True)
        cleanup_thread.start()
        logger.info("Limpieza automática de sesiones iniciada")
    
    def _cleanup_expired_sessions(self):
        """MEJORA: Limpia sesiones expiradas e inactivas"""
        expired_sessions = []
        inactive_sessions = []
        
        current_time = datetime.now(timezone.utc)
        
        for session_id, session in self.active_sessions.items():
            # Verificar expiración por TTL
            if session.is_expired():
                expired_sessions.append(session_id)
                continue
            
            # MEJORA: Verificar inactividad
            if session.last_activity:
                try:
                    last_activity_time = datetime.fromisoformat(session.last_activity)
                    idle_duration = (current_time - last_activity_time).total_seconds()
                    
                    if idle_duration > self.session_idle_timeout:
                        inactive_sessions.append(session_id)
                        logger.info(f"Sesión {session_id[:8]}... inactiva por {int(idle_duration)}s (timeout: {self.session_idle_timeout}s)")
                except Exception as e:
                    logger.warning(f"Error verificando inactividad de sesión {session_id[:8]}...: {e}")
        
        # Terminar sesiones expiradas
        for session_id in expired_sessions:
            self._terminate_session(session_id)
        
        # MEJORA: Terminar sesiones inactivas
        for session_id in inactive_sessions:
            logger.info(f"Terminando sesión inactiva: {session_id[:8]}...")
            self._terminate_session(session_id)
        
        total_cleaned = len(expired_sessions) + len(inactive_sessions)
        if total_cleaned > 0:
            logger.info(f"Limpieza: {len(expired_sessions)} expiradas, {len(inactive_sessions)} inactivas = {total_cleaned} total")
    
    def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Obtiene información de un usuario"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                SELECT * FROM users WHERE user_id = ?
            ''', (user_id,))
            
            user_row = cursor.fetchone()
            if not user_row:
                return None
            
            user = User({
                'user_id': user_row[0],
                'username': user_row[1],
                'email': user_row[2],
                'full_name': user_row[3],
                'password_hash': user_row[4],
                'groups': json.loads(user_row[5] or '[]'),
                'roles': json.loads(user_row[6] or '[]'),
                'status': user_row[7],
                'mfa_enabled': user_row[8],
                'created_at': user_row[9],
                'last_login': user_row[10],
                'failed_attempts': user_row[11],
                'locked_until': user_row[12],
                'tenant_id': user_row[13] if len(user_row) > 13 else self.default_tenant_id
            })
            
            user_dict = user.to_dict()
            user_dict['tenant_id'] = getattr(user, 'tenant_id', self.default_tenant_id)
            return user_dict
            
        except Exception as e:
            logger.error(f"Error obteniendo información de usuario: {e}")
            return None

class IdPConnectorHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el IdP Connector"""
    
    def __init__(self, *args, idp_connector: IdPConnector, **kwargs):
        self.idp_connector = idp_connector
        super().__init__(*args, **kwargs)
    
    def _add_security_headers(self):
        """MEJORA: Añade headers de seguridad a todas las respuestas incluyendo HSTS"""
        # CORRECCIÓN: Protección Clickjacking
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'")
        # Headers adicionales de seguridad
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-XSS-Protection', '1; mode=block')
        self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
        # MEJORA: HSTS header para forzar HTTPS
        if self._is_https_request():
            self.send_header('Strict-Transport-Security', 'max-age=31536000; includeSubDomains; preload')
    
    def _is_https_request(self) -> bool:
        """MEJORA: Verifica si el request es HTTPS"""
        if self.headers.get('X-Forwarded-Proto') == 'https':
            return True
        if self.headers.get('X-Forwarded-Ssl') == 'on':
            return True
        return False
    
    def do_POST(self):
        """Maneja requests POST para autenticación"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            if not post_data:
                self.send_error(400, "No data provided")
                return
            
            request_data = json.loads(post_data.decode())
            
            # Determinar acción
            action = request_data.get('action', '')
            
            if action == 'authenticate':
                self._handle_authentication(request_data)
            elif action == 'validate_session':
                self._handle_session_validation(request_data)
            elif action == 'terminate_session':
                self._handle_session_termination(request_data)
            elif action == 'setup_mfa':  # MEJORA: MFA
                self._handle_setup_mfa(request_data)
            elif action == 'enable_mfa':  # MEJORA: MFA
                self._handle_enable_mfa(request_data)
            elif action == 'refresh_token':  # MEJORA: Refresh token
                self._handle_refresh_token(request_data)
            elif action == 'revoke_refresh_token':  # MEJORA: Revocar refresh token
                self._handle_revoke_refresh_token(request_data)
            elif action == 'revoke_all_refresh_tokens':  # MEJORA: Revocar todos los tokens de usuario
                self._handle_revoke_all_refresh_tokens(request_data)
            elif action == 'regenerate_backup_codes':  # MEJORA: Regenerar backup codes
                self._handle_regenerate_backup_codes(request_data)
            else:
                self.send_error(400, "Invalid action")
                
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error en IdP Connector handler: {e}")
            self.send_error(500, "Internal Server Error")
    
    def do_GET(self):
        """Maneja requests GET para información del sistema"""
        if self.path == "/health":
            self._handle_health_check()
        elif self.path == "/users":
            self._handle_users_list()
        elif self.path == "/sessions":
            self._handle_sessions_list()
        elif self.path == "/metrics":
            self._handle_metrics()
        else:
            self.send_error(404, "Not Found")
    
    def _handle_authentication(self, request_data: Dict[str, Any]):
        """Maneja autenticación de usuario"""
        username = request_data.get('username', '')
        password = request_data.get('password', '')
        mfa_code = request_data.get('mfa_code')  # MEJORA: MFA
        tenant_id = request_data.get('tenant_id') or self.headers.get('X-Tenant-ID')  # MEJORA: Multi-tenant
        device_id = request_data.get('device_id')  # MEJORA: Posture check
        client_ip = self.headers.get('X-Forwarded-For', self.client_address[0])
        user_agent = self.headers.get('User-Agent', '')
        
        if not username or not password:
            self.send_error(400, "Username and password required")
            return
        
        # Autenticar usuario (con soporte multi-tenant y MFA)
        result = self.idp_connector.authenticate_user(username, password, client_ip, user_agent, tenant_id, mfa_code)
        
        # MEJORA: Agregar device_id a metadata de sesión si está disponible y autenticación exitosa
        if result.get('success') and device_id:
            session_id = result.get('session_id')
            if session_id and session_id in self.idp_connector.active_sessions:
                session = self.idp_connector.active_sessions[session_id]
                if hasattr(session, 'metadata'):
                    session.metadata['device_id'] = device_id
                    # Actualizar metadata en BD
                    try:
                        cursor = self.idp_connector.db_conn.cursor()
                        cursor.execute('''
                            UPDATE sessions 
                            SET metadata = ?
                            WHERE session_id = ?
                        ''', (json.dumps(session.metadata), session_id))
                        self.idp_connector.db_conn.commit()
                    except Exception as e:
                        logger.warning(f"Error actualizando metadata de sesión: {e}")
        
        # Responder
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_session_validation(self, request_data: Dict[str, Any]):
        """Maneja validación de sesión"""
        session_id = request_data.get('session_id', '')
        
        if not session_id:
            self.send_error(400, "Session ID required")
            return
        
        # Validar sesión
        session = self.idp_connector.validate_session(session_id)
        
        if session:
            result = {
                'valid': True,
                'session': session.to_dict(),
                'user': self.idp_connector.get_user_info(session.user_id)
            }
        else:
            result = {
                'valid': False,
                'reason': 'Session expired or invalid'
            }
        
        # Responder
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_session_termination(self, request_data: Dict[str, Any]):
        """Maneja terminación de sesión"""
        session_id = request_data.get('session_id', '')
        
        if not session_id:
            self.send_error(400, "Session ID required")
            return
        
        # Terminar sesión
        self.idp_connector._terminate_session(session_id)
        
        result = {
            'success': True,
            'message': 'Session terminated successfully'
        }
        
        # Responder
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_setup_mfa(self, request_data: Dict[str, Any]):
        """MEJORA: Maneja configuración de MFA"""
        user_id = request_data.get('user_id', '')
        
        if not user_id:
            self.send_error(400, "User ID required")
            return
        
        result = self.idp_connector.setup_mfa(user_id)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_enable_mfa(self, request_data: Dict[str, Any]):
        """MEJORA: Maneja habilitación de MFA"""
        user_id = request_data.get('user_id', '')
        verification_code = request_data.get('verification_code', '')
        
        if not user_id or not verification_code:
            self.send_error(400, "User ID and verification code required")
            return
        
        result = self.idp_connector.enable_mfa(user_id, verification_code)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_refresh_token(self, request_data: Dict[str, Any]):
        """MEJORA: Maneja renovación de access token"""
        refresh_token = request_data.get('refresh_token', '')
        
        if not refresh_token:
            self.send_error(400, "Refresh token required")
            return
        
        result = self.idp_connector.refresh_access_token(refresh_token)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_setup_mfa(self, request_data: Dict[str, Any]):
        """MEJORA: Maneja configuración de MFA"""
        user_id = request_data.get('user_id', '')
        
        if not user_id:
            self.send_error(400, "User ID required")
            return
        
        result = self.idp_connector.setup_mfa(user_id)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_enable_mfa(self, request_data: Dict[str, Any]):
        """MEJORA: Maneja habilitación de MFA"""
        user_id = request_data.get('user_id', '')
        verification_code = request_data.get('verification_code', '')
        
        if not user_id or not verification_code:
            self.send_error(400, "User ID and verification code required")
            return
        
        result = self.idp_connector.enable_mfa(user_id, verification_code)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_refresh_token(self, request_data: Dict[str, Any]):
        """MEJORA: Maneja renovación de access token"""
        refresh_token = request_data.get('refresh_token', '')
        
        if not refresh_token:
            self.send_error(400, "Refresh token required")
            return
        
        result = self.idp_connector.refresh_access_token(refresh_token)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_health_check(self):
        """Endpoint de verificación de salud"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": "ztna-idp-connector",
            "version": "1.0.0",
            "active_sessions": len(self.idp_connector.active_sessions)
        }
        
        self.wfile.write(json.dumps(health_status).encode())
    
    def _handle_users_list(self):
        """Lista todos los usuarios"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        
        # Obtener usuarios de la base de datos
        try:
            cursor = self.idp_connector.db_conn.cursor()
            cursor.execute('SELECT user_id, username, email, full_name, status FROM users')
            users = cursor.fetchall()
            
            users_data = []
            for user_row in users:
                users_data.append({
                    'user_id': user_row[0],
                    'username': user_row[1],
                    'email': user_row[2],
                    'full_name': user_row[3],
                    'status': user_row[4]
                })
            
            response = {
                "users": users_data,
                "total": len(users_data)
            }
            
        except Exception as e:
            response = {
                "error": str(e),
                "users": [],
                "total": 0
            }
        
        self.wfile.write(json.dumps(response).encode())
    
    def _handle_sessions_list(self):
        """Lista todas las sesiones activas"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self._add_security_headers()
        self.end_headers()
        
        sessions_data = [s.to_dict() for s in self.idp_connector.active_sessions.values()]
        
        response = {
            "sessions": sessions_data,
            "total": len(sessions_data)
        }
        
        self.wfile.write(json.dumps(response).encode())
    
    def _handle_metrics(self):
        """Endpoint de métricas Prometheus"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self._add_security_headers()
        self.end_headers()
        
        metrics = prometheus_client.generate_latest()
        self.wfile.write(metrics)

def main():
    """Función principal del IdP Connector"""
    try:
        # Configuración
        config = {
            'db_path': 'data/idp_connector.db',
            'session_ttl': 3600,
            'max_failed_attempts': 3,  # Reducido para mayor seguridad
            'lockout_duration': 900,
            'jwt_secret': os.environ.get('JWT_SECRET', 'change-this-secret-in-production'),
            'max_concurrent_sessions': int(os.environ.get('MAX_CONCURRENT_SESSIONS', '3')),
            'default_tenant_id': os.environ.get('DEFAULT_TENANT_ID', 'default'),
            'session_idle_timeout': int(os.environ.get('SESSION_IDLE_TIMEOUT', '1800'))
        }
        
        # Crear IdP Connector
        idp_connector = IdPConnector(config)
        
        # Configurar servidor
        host = "0.0.0.0"
        port = int(os.environ.get('IDP_CONNECTOR_PORT', '8003'))
        
        # Crear servidor HTTP con IdP Connector
        class HandlerWithConnector(IdPConnectorHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, idp_connector=idp_connector, **kwargs)
        
        # MEJORA: Verificar si HTTPS está habilitado
        ssl_enabled = os.environ.get('IDP_CONNECTOR_SSL_ENABLED', 'false').lower() == 'true'
        cert_file = os.environ.get('IDP_CONNECTOR_SSL_CERT', '')
        key_file = os.environ.get('IDP_CONNECTOR_SSL_KEY', '')
        force_https = os.environ.get('FORCE_HTTPS', 'false').lower() == 'true'
        
        # MEJORA: Normalizar rutas de certificados (relativas desde directorio del proyecto)
        if cert_file and not os.path.isabs(cert_file):
            cert_file = os.path.join(os.getcwd(), cert_file)
        if key_file and not os.path.isabs(key_file):
            key_file = os.path.join(os.getcwd(), key_file)
        
        server = HTTPServer((host, port), HandlerWithConnector)
        
        # MEJORA: Configurar SSL/TLS si está habilitado
        if ssl_enabled and cert_file and key_file:
            try:
                import ssl
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.load_cert_chain(cert_file, key_file)
                # MEJORA: Configuración segura de TLS
                context.set_ciphers('ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS')
                context.options |= ssl.OP_NO_SSLv2
                context.options |= ssl.OP_NO_SSLv3
                context.options |= ssl.OP_NO_TLSv1
                context.options |= ssl.OP_NO_TLSv1_1
                server.socket = context.wrap_socket(server.socket, server_side=True)
                logger.info(f"✅ HTTPS/TLS habilitado en IdP Connector con certificado: {cert_file}")
            except Exception as e:
                logger.error(f"❌ Error configurando SSL/TLS: {e}")
                if force_https:
                    logger.error("FORCE_HTTPS está habilitado pero SSL falló. Abortando.")
                    raise
                logger.warning("Continuando sin HTTPS (modo desarrollo)")
        elif force_https:
            logger.error("FORCE_HTTPS está habilitado pero SSL no está configurado. Abortando.")
            raise Exception("HTTPS requerido pero no configurado")
        else:
            logger.warning("⚠️  IdP Connector ejecutándose en HTTP (sin cifrado). Configure SSL para producción.")
        
        logger.info(f"IdP Connector iniciando en {host}:{port} {'(HTTPS)' if ssl_enabled else '(HTTP)'}")
        
        # Iniciar métricas Prometheus
        prometheus_client.start_http_server(9093)
        logger.info("Métricas Prometheus iniciadas en puerto 9093")
        
        # Ejecutar servidor
        server.serve_forever()
        
    except KeyboardInterrupt:
        logger.info("IdP Connector detenido por el usuario")
    except Exception as e:
        logger.error(f"Error fatal en IdP Connector: {e}")
        raise

if __name__ == "__main__":
    main()
