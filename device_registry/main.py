#!/usr/bin/env python3
"""
Device Registry - Sistema de Registro y Validación de Dispositivos Confiables
Registra dispositivos, valida su confiabilidad y mantiene whitelist de dispositivos
"""

import json
import logging
import sqlite3
import threading
import time
import hashlib
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
import hmac
import base64

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DeviceRegistry:
    """Registro centralizado de dispositivos confiables"""
    
    def __init__(self, db_path: str = "data/databases/device_registry.db"):
        self.db_path = db_path
        self.db_conn = None
        self._init_database()
        self._load_devices_cache()
    
    def _init_database(self):
        """Inicializa la base de datos de dispositivos"""
        try:
            self.db_conn = sqlite3.connect(self.db_path, check_same_thread=False)
            cursor = self.db_conn.cursor()
            
            # Tabla de dispositivos
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS devices (
                    device_id TEXT PRIMARY KEY,
                    device_name TEXT NOT NULL,
                    device_type TEXT NOT NULL,
                    user_id TEXT,
                    mac_address TEXT UNIQUE,
                    ip_address TEXT,
                    os_type TEXT,
                    os_version TEXT,
                    hardware_fingerprint TEXT,
                    edr_active BOOLEAN DEFAULT 0,
                    disk_encrypted BOOLEAN DEFAULT 0,
                    antivirus_updated BOOLEAN DEFAULT 0,
                    patch_level_days INTEGER DEFAULT 0,
                    trust_level TEXT DEFAULT 'UNKNOWN',
                    trust_score REAL DEFAULT 0.0,
                    certificate_hash TEXT,
                    registered_at TEXT NOT NULL,
                    last_seen TEXT,
                    status TEXT DEFAULT 'ACTIVE',
                    metadata TEXT
                )
            ''')
            
            # Tabla de certificados de dispositivo
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS device_certificates (
                    certificate_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    certificate_data TEXT NOT NULL,
                    issued_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked BOOLEAN DEFAULT 0,
                    FOREIGN KEY (device_id) REFERENCES devices (device_id)
                )
            ''')
            
            # Tabla de eventos de dispositivo
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS device_events (
                    event_id TEXT PRIMARY KEY,
                    device_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    event_data TEXT,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (device_id) REFERENCES devices (device_id)
                )
            ''')
            
            self.db_conn.commit()
            logger.info("Base de datos de dispositivos inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def _load_devices_cache(self):
        """Carga dispositivos en caché para acceso rápido"""
        self.devices_cache = {}
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('SELECT device_id, trust_level, status FROM devices WHERE status = "ACTIVE"')
            for row in cursor.fetchall():
                self.devices_cache[row[0]] = {
                    'trust_level': row[1],
                    'status': row[2]
                }
        except Exception as e:
            logger.error(f"Error cargando caché de dispositivos: {e}")
    
    def register_device(self, device_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Registra un nuevo dispositivo
        
        Args:
            device_data: {
                'device_name': str,
                'device_type': str,
                'user_id': str (opcional),
                'mac_address': str,
                'ip_address': str,
                'os_type': str,
                'os_version': str,
                'hardware_fingerprint': str,
                'edr_active': bool,
                'disk_encrypted': bool,
                'antivirus_updated': bool,
                'patch_level_days': int
            }
        """
        try:
            device_id = device_data.get('device_id') or str(uuid.uuid4())
            mac_address = device_data.get('mac_address', '')
            
            # Verificar si el dispositivo ya existe
            cursor = self.db_conn.cursor()
            cursor.execute('SELECT device_id FROM devices WHERE mac_address = ?', (mac_address,))
            existing = cursor.fetchone()
            
            if existing:
                device_id = existing[0]
                # Actualizar dispositivo existente
                return self.update_device(device_id, device_data)
            
            # Calcular trust score
            trust_score = self._calculate_trust_score(device_data)
            trust_level = self._determine_trust_level(trust_score)
            
            # Generar certificado de dispositivo
            certificate = self._generate_device_certificate(device_id, device_data)
            
            # Insertar dispositivo
            cursor.execute('''
                INSERT INTO devices 
                (device_id, device_name, device_type, user_id, mac_address, ip_address,
                 os_type, os_version, hardware_fingerprint, edr_active, disk_encrypted,
                 antivirus_updated, patch_level_days, trust_level, trust_score,
                 certificate_hash, registered_at, last_seen, status, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                device_id,
                device_data.get('device_name', 'Unknown'),
                device_data.get('device_type', 'UNKNOWN'),
                device_data.get('user_id'),
                mac_address,
                device_data.get('ip_address', ''),
                device_data.get('os_type', ''),
                device_data.get('os_version', ''),
                device_data.get('hardware_fingerprint', ''),
                device_data.get('edr_active', False),
                device_data.get('disk_encrypted', False),
                device_data.get('antivirus_updated', False),
                device_data.get('patch_level_days', 999),
                trust_level,
                trust_score,
                certificate['hash'],
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat(),
                'ACTIVE',
                json.dumps(device_data.get('metadata', {}))
            ))
            
            # Guardar certificado
            cursor.execute('''
                INSERT INTO device_certificates
                (certificate_id, device_id, certificate_data, issued_at, expires_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                certificate['certificate_id'],
                device_id,
                certificate['data'],
                certificate['issued_at'],
                certificate['expires_at']
            ))
            
            # Registrar evento
            self._log_device_event(device_id, 'REGISTERED', device_data)
            
            self.db_conn.commit()
            self._load_devices_cache()
            
            logger.info(f"Dispositivo registrado: {device_id} (Trust: {trust_level})")
            
            return {
                'success': True,
                'device_id': device_id,
                'trust_level': trust_level,
                'trust_score': trust_score,
                'certificate': certificate
            }
            
        except Exception as e:
            logger.error(f"Error registrando dispositivo: {e}")
            return {'success': False, 'error': str(e)}
    
    def update_device(self, device_id: str, device_data: Dict[str, Any]) -> Dict[str, Any]:
        """Actualiza información de un dispositivo"""
        try:
            cursor = self.db_conn.cursor()
            
            # Recalcular trust score
            trust_score = self._calculate_trust_score(device_data)
            trust_level = self._determine_trust_level(trust_score)
            
            # Actualizar dispositivo
            cursor.execute('''
                UPDATE devices SET
                    device_name = ?,
                    ip_address = ?,
                    os_type = ?,
                    os_version = ?,
                    edr_active = ?,
                    disk_encrypted = ?,
                    antivirus_updated = ?,
                    patch_level_days = ?,
                    trust_level = ?,
                    trust_score = ?,
                    last_seen = ?,
                    metadata = ?
                WHERE device_id = ?
            ''', (
                device_data.get('device_name'),
                device_data.get('ip_address', ''),
                device_data.get('os_type', ''),
                device_data.get('os_version', ''),
                device_data.get('edr_active', False),
                device_data.get('disk_encrypted', False),
                device_data.get('antivirus_updated', False),
                device_data.get('patch_level_days', 999),
                trust_level,
                trust_score,
                datetime.now(timezone.utc).isoformat(),
                json.dumps(device_data.get('metadata', {})),
                device_id
            ))
            
            # Registrar evento
            self._log_device_event(device_id, 'UPDATED', device_data)
            
            self.db_conn.commit()
            self._load_devices_cache()
            
            return {
                'success': True,
                'device_id': device_id,
                'trust_level': trust_level,
                'trust_score': trust_score
            }
            
        except Exception as e:
            logger.error(f"Error actualizando dispositivo: {e}")
            return {'success': False, 'error': str(e)}
    
    def validate_device(self, device_id: str, certificate_hash: Optional[str] = None) -> Dict[str, Any]:
        """Valida si un dispositivo es confiable"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                SELECT device_id, trust_level, trust_score, status, certificate_hash
                FROM devices
                WHERE device_id = ?
            ''', (device_id,))
            
            device = cursor.fetchone()
            
            if not device:
                return {
                    'valid': False,
                    'reason': 'Device not registered'
                }
            
            if device[3] != 'ACTIVE':
                return {
                    'valid': False,
                    'reason': f'Device status: {device[3]}'
                }
            
            # Verificar certificado si se proporciona
            if certificate_hash and device[4] != certificate_hash:
                return {
                    'valid': False,
                    'reason': 'Invalid certificate'
                }
            
            return {
                'valid': True,
                'device_id': device[0],
                'trust_level': device[1],
                'trust_score': device[2],
                'status': device[3]
            }
            
        except Exception as e:
            logger.error(f"Error validando dispositivo: {e}")
            return {'valid': False, 'reason': str(e)}
    
    def get_device_info(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Obtiene información completa de un dispositivo"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('SELECT * FROM devices WHERE device_id = ?', (device_id,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            columns = [desc[0] for desc in cursor.description]
            device_info = dict(zip(columns, row))
            
            # Parsear metadata
            if device_info.get('metadata'):
                device_info['metadata'] = json.loads(device_info['metadata'])
            
            return device_info
            
        except Exception as e:
            logger.error(f"Error obteniendo información de dispositivo: {e}")
            return None
    
    def list_devices(self, user_id: Optional[str] = None, trust_level: Optional[str] = None) -> List[Dict[str, Any]]:
        """Lista dispositivos registrados"""
        try:
            cursor = self.db_conn.cursor()
            
            query = 'SELECT device_id, device_name, device_type, user_id, trust_level, trust_score, status, last_seen FROM devices WHERE 1=1'
            params = []
            
            if user_id:
                query += ' AND user_id = ?'
                params.append(user_id)
            
            if trust_level:
                query += ' AND trust_level = ?'
                params.append(trust_level)
            
            query += ' ORDER BY registered_at DESC'
            
            cursor.execute(query, params)
            devices = []
            
            for row in cursor.fetchall():
                devices.append({
                    'device_id': row[0],
                    'device_name': row[1],
                    'device_type': row[2],
                    'user_id': row[3],
                    'trust_level': row[4],
                    'trust_score': row[5],
                    'status': row[6],
                    'last_seen': row[7]
                })
            
            return devices
            
        except Exception as e:
            logger.error(f"Error listando dispositivos: {e}")
            return []
    
    def _calculate_trust_score(self, device_data: Dict[str, Any]) -> float:
        """Calcula el score de confianza del dispositivo"""
        score = 0.0
        max_score = 100.0
        
        # EDR activo: +30 puntos
        if device_data.get('edr_active', False):
            score += 30.0
        
        # Disco encriptado: +25 puntos
        if device_data.get('disk_encrypted', False):
            score += 25.0
        
        # Antivirus actualizado: +20 puntos
        if device_data.get('antivirus_updated', False):
            score += 20.0
        
        # Nivel de parches: hasta 25 puntos
        patch_days = device_data.get('patch_level_days', 999)
        if patch_days <= 7:
            score += 25.0
        elif patch_days <= 30:
            score += 15.0
        elif patch_days <= 90:
            score += 5.0
        
        return min(score, max_score)
    
    def _determine_trust_level(self, trust_score: float) -> str:
        """Determina el nivel de confianza basado en el score"""
        if trust_score >= 80:
            return 'HIGH'
        elif trust_score >= 50:
            return 'MEDIUM'
        elif trust_score >= 20:
            return 'LOW'
        else:
            return 'UNKNOWN'
    
    def _generate_device_certificate(self, device_id: str, device_data: Dict[str, Any]) -> Dict[str, Any]:
        """Genera un certificado para el dispositivo"""
        certificate_id = str(uuid.uuid4())
        issued_at = datetime.now(timezone.utc)
        expires_at = issued_at + timedelta(days=365)  # Válido por 1 año
        
        # Crear datos del certificado
        cert_data = {
            'device_id': device_id,
            'device_name': device_data.get('device_name', ''),
            'mac_address': device_data.get('mac_address', ''),
            'hardware_fingerprint': device_data.get('hardware_fingerprint', ''),
            'issued_at': issued_at.isoformat(),
            'expires_at': expires_at.isoformat()
        }
        
        # Generar hash del certificado
        cert_string = json.dumps(cert_data, sort_keys=True)
        cert_hash = hashlib.sha256(cert_string.encode()).hexdigest()
        
        # Firmar con secreto (en producción usar clave privada)
        secret = "device_registry_secret_key"  # En producción: variable de entorno
        signature = hmac.new(secret.encode(), cert_string.encode(), hashlib.sha256).hexdigest()
        
        cert_data['signature'] = signature
        cert_data_encoded = base64.b64encode(json.dumps(cert_data).encode()).decode()
        
        return {
            'certificate_id': certificate_id,
            'data': cert_data_encoded,
            'hash': cert_hash,
            'issued_at': issued_at.isoformat(),
            'expires_at': expires_at.isoformat()
        }
    
    def _log_device_event(self, device_id: str, event_type: str, event_data: Dict[str, Any]):
        """Registra un evento de dispositivo"""
        try:
            cursor = self.db_conn.cursor()
            cursor.execute('''
                INSERT INTO device_events (event_id, device_id, event_type, event_data, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                str(uuid.uuid4()),
                device_id,
                event_type,
                json.dumps(event_data),
                datetime.now(timezone.utc).isoformat()
            ))
            self.db_conn.commit()
        except Exception as e:
            logger.error(f"Error registrando evento de dispositivo: {e}")


class DeviceRegistryHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el Device Registry"""
    
    device_registry = None
    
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
            
            if action == 'register':
                self._handle_register(request_data)
            elif action == 'validate':
                self._handle_validate(request_data)
            elif action == 'update':
                self._handle_update(request_data)
            else:
                self.send_error(400, "Invalid action")
                
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error en Device Registry handler: {e}")
            self.send_error(500, "Internal Server Error")
    
    def do_GET(self):
        """Maneja requests GET"""
        if self.path == "/health":
            self._handle_health_check()
        elif self.path.startswith("/devices"):
            self._handle_list_devices()
        elif self.path.startswith("/device/"):
            device_id = self.path.split("/device/")[1]
            self._handle_get_device(device_id)
        else:
            self.send_error(404, "Not Found")
    
    def _handle_register(self, request_data: Dict[str, Any]):
        """Maneja registro de dispositivo"""
        device_data = request_data.get('device_data', {})
        result = self.device_registry.register_device(device_data)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_validate(self, request_data: Dict[str, Any]):
        """Maneja validación de dispositivo"""
        device_id = request_data.get('device_id', '')
        certificate_hash = request_data.get('certificate_hash')
        
        result = self.device_registry.validate_device(device_id, certificate_hash)
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_update(self, request_data: Dict[str, Any]):
        """Maneja actualización de dispositivo"""
        device_id = request_data.get('device_id', '')
        device_data = request_data.get('device_data', {})
        
        result = self.device_registry.update_device(device_id, device_data)
        
        self.send_response(200 if result.get('success') else 400)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_list_devices(self):
        """Maneja listado de dispositivos"""
        query_params = self.path.split('?')
        user_id = None
        trust_level = None
        
        if len(query_params) > 1:
            params = query_params[1].split('&')
            for param in params:
                if '=' in param:
                    key, value = param.split('=')
                    if key == 'user_id':
                        user_id = value
                    elif key == 'trust_level':
                        trust_level = value
        
        devices = self.device_registry.list_devices(user_id, trust_level)
        
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'devices': devices}).encode())
    
    def _handle_get_device(self, device_id: str):
        """Maneja obtención de información de dispositivo"""
        device_info = self.device_registry.get_device_info(device_id)
        
        if device_info:
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(device_info).encode())
        else:
            self.send_error(404, "Device not found")
    
    def _handle_health_check(self):
        """Maneja health check"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        response = {
            'status': 'healthy',
            'service': 'Device Registry',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        self.wfile.write(json.dumps(response).encode())
    
    def log_message(self, format, *args):
        """Override para logging personalizado"""
        logger.info(f"{self.address_string()} - {format % args}")


def main():
    """Función principal"""
    host = '0.0.0.0'
    port = 8006
    
    logger.info("=" * 60)
    logger.info("Device Registry - Sistema de Registro de Dispositivos")
    logger.info("=" * 60)
    logger.info(f"Iniciando servidor en {host}:{port}")
    
    # Inicializar Device Registry
    device_registry = DeviceRegistry()
    DeviceRegistryHandler.device_registry = device_registry
    
    # Crear servidor HTTP
    server = HTTPServer((host, port), DeviceRegistryHandler)
    
    logger.info(f"✅ Device Registry iniciado en http://{host}:{port}")
    logger.info("Endpoints disponibles:")
    logger.info("  POST / - register, validate, update")
    logger.info("  GET /health - Health check")
    logger.info("  GET /devices - Listar dispositivos")
    logger.info("  GET /device/{device_id} - Información de dispositivo")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("\n🛑 Deteniendo Device Registry...")
        server.shutdown()
        logger.info("✅ Device Registry detenido")


if __name__ == "__main__":
    main()


