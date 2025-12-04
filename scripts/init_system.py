#!/usr/bin/env python3
"""
Script de Inicialización del Sistema ZTNA
Crea directorios, bases de datos y configuración inicial
"""

import os
import sys
import sqlite3
import logging
import argparse
from pathlib import Path
import json
import yaml
from datetime import datetime, timezone

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SystemInitializer:
    """Inicializador del sistema ZTNA"""
    
    def __init__(self, config: dict):
        self.config = config
        self.base_dir = Path(config.get('base_dir', '.'))
        self.data_dir = self.base_dir / 'data'
        self.logs_dir = self.base_dir / 'logs'
        self.backups_dir = self.base_dir / 'backups'
        self.ssl_dir = self.base_dir / 'ssl'
        
    def create_directories(self):
        """Crea directorios del sistema"""
        logger.info("Creando directorios del sistema...")
        
        directories = [
            self.data_dir,
            self.logs_dir,
            self.backups_dir,
            self.ssl_dir,
            self.data_dir / 'databases',
            self.data_dir / 'temp',
            self.logs_dir / 'audit',
            self.logs_dir / 'system',
            self.backups_dir / 'daily',
            self.backups_dir / 'weekly',
            self.backups_dir / 'monthly'
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"Directorio creado: {directory}")
    
    def create_ssl_certificates(self):
        """Crea certificados SSL básicos para desarrollo"""
        logger.info("Creando certificados SSL...")
        
        try:
            # Crear certificado autofirmado básico
            cert_file = self.ssl_dir / 'cert.pem'
            key_file = self.ssl_dir / 'key.pem'
            
            if not cert_file.exists() or not key_file.exists():
                # En desarrollo, crear certificados básicos
                self._create_basic_ssl_certs(cert_file, key_file)
                logger.info("Certificados SSL creados")
            else:
                logger.info("Certificados SSL ya existen")
                
        except Exception as e:
            logger.warning(f"No se pudieron crear certificados SSL: {e}")
    
    def _create_basic_ssl_certs(self, cert_file: Path, key_file: Path):
        """Crea certificados SSL básicos para desarrollo"""
        # En producción, usar OpenSSL o similar
        # Aquí solo creamos archivos de placeholder
        
        cert_content = """-----BEGIN CERTIFICATE-----
MIIDXTCCAkWgAwIBAgIJAKoK/OvH8T5NMA0GCSqGSIb3DQEBCwUAMEUxCzAJBgNV
BAYTAkFVMRMwEQYDVQQIDApTb21lLVN0YXRlMSEwHwYDVQQKDBhJbnRlcm5ldCBX
aWRnaXRzIFB0eSBMdGQwHhcNMjQwODE5MjAwMDAwWhcNMjUwODE5MjAwMDAwWjBF
MQswCQYDVQQGEwJBVTETMBEGA1UECAwKU29tZS1TYXRlMSEwHwYDVQQKDBhJbnRl
cm5ldCBXaWRnaXRzIFB0eSBMdGQwggEiMA0GCSqGSIb3DQEBAQUAA4IBDwAwggEK
AoIBAQC7VJTUt9Us8cKjMzEfYyjiWA4R4/M2bS1GB4t7NXp98C3SC6dVMvDuict
GeiTZg3uHt0Tf8VPFxqlEBRc8+m/5e5+kpXKPcl7TgYemGbYdTBkyURVx5j+U5va
Deue6m5m2zk8iNPa6Wvmagay1S8/Zas3m4j6GLUyejHjkGF3HAV4yZJ3ojV50Wg/
jHKEc2y1eWgXk2w+B4F8A0jEMTr9R9Y+RrogHQc6R6MCpXQWq8dAPrPmfsi47Ew
m4VD34mdjG+W7dPghJIPjq8otn+1DqMNa9woHZB59vXsT4wngBKmH3j3utRRIHB
v7CqhAQwAgMBAAGjUzBRMB0GA1UdDgQWBBTafI+O2maT6n4VhmQKxLqZrQkQDAf
BgNVHSMEGDAWgBTafI+O2maT6n4VhmQKxLqZrQkQDAMBgNVHRMEBTADAQH/MA0G
CSqGSIb3DQEBCwUAA4IBAQBXXM27XUdQrBs82+yNopJcF5/M3bY1aChqS5+cbRuXb2rJ4L3T/DuH8oKmjB+dn5HqZecY9v2v3fCrR5Gf7Na4f3Bkk78t5SbR1xJ
-----END CERTIFICATE-----"""
        
        key_content = """-----BEGIN PRIVATE KEY-----
MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7VJTUt9Us8cKj
MzEfYyjiWA4R4/M2bS1GB4t7NXp98C3SC6dVMvDuictGeiTZg3uHt0Tf8VPFxql
EBRc8+m/5e5+kpXKPcl7TgYemGbYdTBkyURVx5j+U5vaDeue6m5m2zk8iNPa6Wv
magay1S8/Zas3m4j6GLUyejHjkGF3HAV4yZJ3ojV50Wg/jHKEc2y1eWgXk2w+B4
F8A0jEMTr9R9Y+RrogHQc6R6MCpXQWq8dAPrPmfsi47Ewm4VD34mdjG+W7dPghJ
IPjq8otn+1DqMNa9woHZB59vXsT4wngBKmH3j3utRRIHBv7CqhAQwAgMBAAGjUz
BRMB0GA1UdDgQWBBTafI+O2maT6n4VhmQKxLqZrQkQDAfBgNVHSMEGDAWgBTaf
I+O2maT6n4VhmQKxLqZrQkQDAMBgNVHRMEBTADAQH/MA0GCSqGSIb3DQEBCwUA
A4IBAQBXXM27XUdQrBs82+yNopJcF5/M3bY1aChqS5+cbRuXb2rJ4L3T/DuH8oK
mjB+dn5HqZecY9v2v3fCrR5Gf7Na4f3Bkk78t5SbR1xJ
-----END PRIVATE KEY-----"""
        
        cert_file.write_text(cert_content)
        key_file.write_text(key_content)
    
    def initialize_databases(self):
        """Inicializa bases de datos del sistema"""
        logger.info("Inicializando bases de datos...")
        
        databases = [
            ('edge_gateway.db', self._init_edge_gateway_db),
            ('policy_engine.db', self._init_policy_engine_db),
            ('risk_evaluator.db', self._init_risk_evaluator_db),
            ('idp_connector.db', self._init_idp_connector_db),
            ('audit_logger.db', self._init_audit_logger_db)
        ]
        
        for db_name, init_func in databases:
            db_path = self.data_dir / 'databases' / db_name
            try:
                init_func(db_path)
                logger.info(f"Base de datos inicializada: {db_name}")
            except Exception as e:
                logger.error(f"Error inicializando {db_name}: {e}")
    
    def _init_edge_gateway_db(self, db_path: Path):
        """Inicializa base de datos del Edge Gateway"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Tabla de sesiones
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                last_activity TEXT NOT NULL,
                client_ip TEXT,
                user_agent TEXT,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')
        
        # Tabla de requests
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS requests (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                method TEXT NOT NULL,
                url TEXT NOT NULL,
                client_ip TEXT NOT NULL,
                user_agent TEXT,
                decision TEXT NOT NULL,
                risk_level TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _init_policy_engine_db(self, db_path: Path):
        """Inicializa base de datos del Policy Engine"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Tabla de políticas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS policies (
                policy_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'ACTIVA',
                priority INTEGER DEFAULT 0,
                policy_data TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        ''')
        
        # Tabla de evaluaciones
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS evaluations (
                id TEXT PRIMARY KEY,
                policy_id TEXT,
                request_data TEXT,
                decision TEXT,
                risk_score INTEGER,
                timestamp TEXT,
                FOREIGN KEY (policy_id) REFERENCES policies (policy_id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _init_risk_evaluator_db(self, db_path: Path):
        """Inicializa base de datos del Risk Evaluator"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Tabla de evaluaciones de riesgo
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_evaluations (
                id TEXT PRIMARY KEY,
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
        
        conn.commit()
        conn.close()
    
    def _init_idp_connector_db(self, db_path: Path):
        """Inicializa base de datos del IdP Connector"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Tabla de usuarios
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                groups TEXT,
                roles TEXT,
                status TEXT DEFAULT 'ACTIVE',
                mfa_enabled BOOLEAN DEFAULT FALSE,
                created_at TEXT,
                last_login TEXT,
                failed_attempts INTEGER DEFAULT 0,
                locked_until TEXT
            )
        ''')
        
        # Tabla de sesiones
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                last_activity TEXT NOT NULL,
                client_ip TEXT,
                user_agent TEXT,
                is_active BOOLEAN DEFAULT TRUE,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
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
        
        conn.commit()
        conn.close()
    
    def _init_audit_logger_db(self, db_path: Path):
        """Inicializa base de datos del Audit Logger"""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Tabla principal de eventos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_events (
                event_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                user_id TEXT,
                session_id TEXT,
                client_ip TEXT,
                resource TEXT,
                action TEXT,
                result TEXT,
                details TEXT,
                risk_score INTEGER,
                policy_applied TEXT,
                hash TEXT NOT NULL,
                compressed BOOLEAN DEFAULT FALSE,
                encrypted BOOLEAN DEFAULT FALSE
            )
        ''')
        
        # Tabla de índices para búsquedas rápidas
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_events(timestamp)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_user_id ON audit_events(user_id)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_event_type ON audit_events(event_type)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_severity ON audit_events(severity)
        ''')
        
        # Tabla de estadísticas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_stats (
                id TEXT PRIMARY KEY,
                stat_name TEXT NOT NULL,
                stat_value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def create_config_files(self):
        """Crea archivos de configuración iniciales"""
        logger.info("Creando archivos de configuración...")
        
        # Configuración de logging
        logging_config = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
                },
                'detailed': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
                }
            },
            'handlers': {
                'console': {
                    'class': 'logging.StreamHandler',
                    'level': 'INFO',
                    'formatter': 'standard',
                    'stream': 'ext://sys.stdout'
                },
                'file': {
                    'class': 'logging.FileHandler',
                    'level': 'DEBUG',
                    'formatter': 'detailed',
                    'filename': str(self.logs_dir / 'system' / 'ztna.log'),
                    'mode': 'a'
                },
                'audit_file': {
                    'class': 'logging.FileHandler',
                    'level': 'INFO',
                    'formatter': 'detailed',
                    'filename': str(self.logs_dir / 'audit' / 'audit.log'),
                    'mode': 'a'
                }
            },
            'loggers': {
                '': {
                    'handlers': ['console', 'file'],
                    'level': 'INFO',
                    'propagate': True
                },
                'audit': {
                    'handlers': ['audit_file'],
                    'level': 'INFO',
                    'propagate': False
                }
            }
        }
        
        config_dir = self.base_dir / 'config'
        config_dir.mkdir(exist_ok=True)
        
        # Guardar configuración de logging
        logging_config_file = config_dir / 'logging.conf'
        with open(logging_config_file, 'w') as f:
            yaml.dump(logging_config, f, default_flow_style=False)
        
        # Configuración de monitoreo
        monitoring_config = {
            'prometheus': {
                'enabled': True,
                'port': 9090,
                'path': '/metrics'
            },
            'health_checks': {
                'enabled': True,
                'interval': 30,
                'timeout': 10
            },
            'alerts': {
                'enabled': True,
                'email': 'admin@company.com',
                'slack': '#security-alerts'
            }
        }
        
        monitoring_config_file = config_dir / 'monitoring.conf'
        with open(monitoring_config_file, 'w') as f:
            yaml.dump(monitoring_config, f, default_flow_style=False)
        
        # Configuración de seguridad
        security_config = {
            'encryption': {
                'algorithm': 'AES-256-GCM',
                'key_rotation_days': 90
            },
            'authentication': {
                'jwt_secret': 'change-this-in-production',
                'jwt_expiry': '1h',
                'refresh_token_expiry': '7d'
            },
            'authorization': {
                'rbac_enabled': True,
                'abac_enabled': True
            },
            'audit': {
                'retention_days': 2555,
                'encryption_enabled': True,
                'compression_enabled': True
            }
        }
        
        security_config_file = config_dir / 'security.conf'
        with open(security_config_file, 'w') as f:
            yaml.dump(security_config, f, default_flow_style=False)
        
        logger.info("Archivos de configuración creados")
    
    def create_sample_data(self):
        """Crea datos de muestra para testing"""
        logger.info("Creando datos de muestra...")
        
        # Crear usuarios de muestra
        self._create_sample_users()
        
        # Crear políticas de muestra
        self._create_sample_policies()
        
        logger.info("Datos de muestra creados")
    
    def _create_sample_users(self):
        """Crea usuarios de muestra"""
        db_path = self.data_dir / 'databases' / 'idp_connector.db'
        
        if not db_path.exists():
            return
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Verificar si ya existen usuarios
        cursor.execute('SELECT COUNT(*) FROM users')
        if cursor.fetchone()[0] > 0:
            conn.close()
            return
        
        # Usuarios de muestra
        sample_users = [
            ('admin-001', 'admin', 'admin@company.com', 'Administrador del Sistema', 'admin123', ['administracion', 'sistemas'], ['admin', 'supervisor']),
            ('contador-001', 'contador1', 'juan.perez@company.com', 'Juan Pérez', 'cont123', ['contabilidad', 'finanzas'], ['contador', 'analista']),
            ('rrhh-001', 'rrhh1', 'carlos.lopez@company.com', 'Carlos López', 'rrhh123', ['rrhh', 'administracion'], ['rrhh', 'supervisor']),
            ('desarrollador-001', 'dev1', 'ana.martinez@company.com', 'Ana Martínez', 'dev123', ['desarrollo', 'ingenieria'], ['desarrollador', 'senior']),
            ('auditor-001', 'auditor1', 'pedro.garcia@company.com', 'Pedro García', 'aud123', ['auditoria', 'compliance'], ['auditor', 'interno'])
        ]
        
        for user_data in sample_users:
            # Hash de contraseña (en producción usar bcrypt)
            password_hash = f"hash_{user_data[4]}"  # Placeholder
            
            cursor.execute('''
                INSERT INTO users 
                (user_id, username, email, full_name, password_hash, groups, roles, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_data[0],
                user_data[1],
                user_data[2],
                user_data[3],
                password_hash,
                json.dumps(user_data[5]),
                json.dumps(user_data[6]),
                datetime.now(timezone.utc).isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def _create_sample_policies(self):
        """Crea políticas de muestra"""
        db_path = self.data_dir / 'databases' / 'policy_engine.db'
        
        if not db_path.exists():
            return
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Verificar si ya existen políticas
        cursor.execute('SELECT COUNT(*) FROM policies')
        if cursor.fetchone()[0] > 0:
            conn.close()
            return
        
        # Políticas de muestra
        sample_policies = [
            ('POLITICA_ADMIN', 'Política de Administración', 'Acceso completo para administradores', 'ACTIVA', 10),
            ('POLITICA_CONTABILIDAD', 'Política de Contabilidad', 'Acceso a archivos financieros', 'ACTIVA', 20),
            ('POLITICA_RRHH', 'Política de Recursos Humanos', 'Acceso a información de personal', 'ACTIVA', 30),
            ('POLITICA_DESARROLLO', 'Política de Desarrollo', 'Acceso a código y documentación técnica', 'ACTIVA', 40),
            ('POLITICA_AUDITORIA', 'Política de Auditoría', 'Acceso de solo lectura para auditoría', 'ACTIVA', 50)
        ]
        
        for policy_data in sample_policies:
            cursor.execute('''
                INSERT INTO policies 
                (policy_id, name, description, status, priority, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                str(policy_data[0]),
                policy_data[1],
                policy_data[2],
                policy_data[3],
                policy_data[4],
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat()
            ))
        
        conn.commit()
        conn.close()
    
    def create_backup_script(self):
        """Crea script de backup automático"""
        logger.info("Creando script de backup...")
        
        backup_script = self.base_dir / 'scripts' / 'backup_system.py'
        
        if not backup_script.exists():
            # Crear script básico de backup
            script_content = '''#!/usr/bin/env python3
"""
Script de Backup del Sistema ZTNA
Ejecutar manualmente o configurar como cron job
"""

import os
import sys
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

def create_backup():
    """Crea backup del sistema"""
    base_dir = Path(".")
    backup_dir = base_dir / "backups" / "daily"
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"ztna_backup_{timestamp}"
    backup_path = backup_dir / backup_name
    
    # Crear directorio de backup
    backup_path.mkdir(exist_ok=True)
    
    # Copiar directorios importantes
    dirs_to_backup = ["data", "config", "policies"]
    for dir_name in dirs_to_backup:
        src = base_dir / dir_name
        if src.exists():
            dst = backup_path / dir_name
            shutil.copytree(src, dst)
    
    # Crear archivo ZIP
    zip_path = backup_dir / f"{backup_name}.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(backup_path):
            for file in files:
                file_path = Path(root) / file
                arcname = file_path.relative_to(backup_path)
                zipf.write(file_path, arcname)
    
    # Limpiar directorio temporal
    shutil.rmtree(backup_path)
    
    print(f"Backup creado: {zip_path}")

if __name__ == "__main__":
    create_backup()
'''
            
            backup_script.write_text(script_content)
            backup_script.chmod(0o755)  # Hacer ejecutable
            
            logger.info("Script de backup creado")
    
    def create_startup_script(self):
        """Crea script de inicio del sistema"""
        logger.info("Creando script de inicio...")
        
        startup_script = self.base_dir / 'scripts' / 'start_all.py'
        
        if not startup_script.exists():
            script_content = '''#!/usr/bin/env python3
"""
Script de Inicio del Sistema ZTNA
Inicia todos los módulos del sistema
"""

import subprocess
import time
import sys
from pathlib import Path

def start_services():
    """Inicia todos los servicios del sistema"""
    base_dir = Path(".")
    
    # Lista de servicios a iniciar
    services = [
        ("Edge Gateway", "edge_gateway/main.py", 8080),
        ("Policy Engine", "policy_engine/main.py", 8001),
        ("Risk Evaluator", "risk_evaluator/main.py", 8002),
        ("IdP Connector", "idp_connector/main.py", 8003),
        ("Audit Logger", "audit_logger/main.py", 8004)
    ]
    
    processes = []
    
    print("Iniciando servicios del sistema ZTNA...")
    
    for service_name, script_path, port in services:
        script_file = base_dir / script_path
        
        if script_file.exists():
            try:
                # Iniciar servicio
                process = subprocess.Popen([
                    sys.executable, str(script_file)
                ], cwd=str(base_dir))
                
                processes.append((service_name, process, port))
                print(f"✓ {service_name} iniciado (PID: {process.pid})")
                
                # Esperar un poco entre servicios
                time.sleep(2)
                
            except Exception as e:
                print(f"✗ Error iniciando {service_name}: {e}")
        else:
            print(f"✗ Script no encontrado: {script_path}")
    
    print("\\nServicios iniciados. Presiona Ctrl+C para detener.")
    print("Puertos disponibles:")
    for service_name, process, port in processes:
        print(f"  {service_name}: http://localhost:{port}")
    
    try:
        # Mantener script ejecutándose
        while True:
            time.sleep(1)
            
            # Verificar si algún proceso murió
            for service_name, process, port in processes[:]:
                if process.poll() is not None:
                    print(f"⚠ {service_name} se detuvo inesperadamente")
                    processes.remove((service_name, process, port))
            
    except KeyboardInterrupt:
        print("\\nDeteniendo servicios...")
        
        for service_name, process, port in processes:
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"✓ {service_name} detenido")
            except subprocess.TimeoutExpired:
                process.kill()
                print(f"⚠ {service_name} forzado a detener")
        
        print("Sistema detenido.")

if __name__ == "__main__":
    start_services()
'''
            
            startup_script.write_text(script_content)
            startup_script.chmod(0o755)  # Hacer ejecutable
            
            logger.info("Script de inicio creado")
    
    def run_health_check(self):
        """Ejecuta verificación de salud del sistema"""
        logger.info("Ejecutando verificación de salud...")
        
        health_status = {
            'directories': {},
            'databases': {},
            'config_files': {},
            'overall_status': 'HEALTHY'
        }
        
        # Verificar directorios
        required_dirs = [
            self.data_dir,
            self.logs_dir,
            self.backups_dir,
            self.ssl_dir
        ]
        
        for directory in required_dirs:
            if directory.exists():
                health_status['directories'][str(directory)] = 'OK'
            else:
                health_status['directories'][str(directory)] = 'MISSING'
                health_status['overall_status'] = 'DEGRADED'
        
        # Verificar bases de datos
        db_files = [
            'edge_gateway.db',
            'policy_engine.db',
            'risk_evaluator.db',
            'idp_connector.db',
            'audit_logger.db'
        ]
        
        for db_file in db_files:
            db_path = self.data_dir / 'databases' / db_file
            if db_path.exists():
                health_status['databases'][db_file] = 'OK'
            else:
                health_status['databases'][db_file] = 'MISSING'
                health_status['overall_status'] = 'DEGRADED'
        
        # Verificar archivos de configuración
        config_files = [
            'logging.conf',
            'monitoring.conf',
            'security.conf'
        ]
        
        for config_file in config_files:
            config_path = self.base_dir / 'config' / config_file
            if config_path.exists():
                health_status['config_files'][config_file] = 'OK'
            else:
                health_status['config_files'][config_file] = 'MISSING'
                health_status['overall_status'] = 'DEGRADED'
        
        # Mostrar estado
        print(f"\\nEstado del Sistema: {health_status['overall_status']}")
        print("=" * 50)
        
        print("\\nDirectorios:")
        for directory, status in health_status['directories'].items():
            print(f"  {directory}: {status}")
        
        print("\\nBases de Datos:")
        for database, status in health_status['databases'].items():
            print(f"  {database}: {status}")
        
        print("\\nArchivos de Configuración:")
        for config_file, status in health_status['config_files'].items():
            print(f"  {config_file}: {status}")
        
        return health_status['overall_status'] == 'HEALTHY'
    
    def initialize_system(self):
        """Inicializa todo el sistema"""
        logger.info("Iniciando inicialización del sistema ZTNA...")
        
        try:
            # Crear directorios
            self.create_directories()
            
            # Crear certificados SSL
            self.create_ssl_certificates()
            
            # Inicializar bases de datos
            self.initialize_databases()
            
            # Crear archivos de configuración
            self.create_config_files()
            
            # Crear datos de muestra
            self.create_sample_data()
            
            # Crear scripts de utilidad
            self.create_backup_script()
            self.create_startup_script()
            
            # Verificar salud del sistema
            system_healthy = self.run_health_check()
            
            if system_healthy:
                logger.info("Sistema ZTNA inicializado exitosamente!")
                print("\\n🎉 Sistema ZTNA inicializado exitosamente!")
                print("\\nPróximos pasos:")
                print("1. Revisar configuración en archivos .env y config/")
                print("2. Ejecutar: python scripts/start_all.py")
                print("3. Verificar endpoints de salud en cada servicio")
                print("4. Configurar monitoreo y alertas")
            else:
                logger.warning("Sistema inicializado con advertencias")
                print("\\n⚠ Sistema inicializado con advertencias")
                print("Revisar logs para más detalles")
            
            return system_healthy
            
        except Exception as e:
            logger.error(f"Error en inicialización: {e}")
            print(f"\\n❌ Error en inicialización: {e}")
            return False

def main():
    """Función principal"""
    parser = argparse.ArgumentParser(description='Inicializador del Sistema ZTNA')
    parser.add_argument('--base-dir', default='.', help='Directorio base del sistema')
    parser.add_argument('--skip-health-check', action='store_true', help='Saltar verificación de salud')
    parser.add_argument('--verbose', '-v', action='store_true', help='Modo verbose')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Configuración
    config = {
        'base_dir': args.base_dir
    }
    
    # Crear inicializador
    initializer = SystemInitializer(config)
    
    # Inicializar sistema
    success = initializer.initialize_system()
    
    if not args.skip_health_check:
        initializer.run_health_check()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
