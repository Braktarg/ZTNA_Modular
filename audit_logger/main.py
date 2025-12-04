#!/usr/bin/env python3
"""
Audit Logger - Sistema de Auditoría ZTNA
Registra y audita todas las actividades del sistema
"""

import json
import logging
import sqlite3
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
import hashlib
import uuid
import gzip
import base64
from http.server import HTTPServer, BaseHTTPRequestHandler
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge
from cryptography.fernet import Fernet

# Métricas de Prometheus
AUDIT_EVENTS = Counter('ztna_audit_events_total', 'Total audit events', ['event_type', 'severity'])
AUDIT_STORAGE_SIZE = Gauge('ztna_audit_storage_bytes', 'Audit log storage size in bytes')
AUDIT_COMPRESSION_RATIO = Gauge('ztna_audit_compression_ratio', 'Audit log compression ratio')
AUDIT_PROCESSING_TIME = Histogram('ztna_audit_processing_seconds', 'Audit event processing time in seconds')

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AuditEvent:
    """Clase que representa un evento de auditoría"""
    
    def __init__(self, event_data: Dict[str, Any]):
        self.event_id = event_data.get('event_id', str(uuid.uuid4()))
        self.timestamp = event_data.get('timestamp', datetime.now(timezone.utc).isoformat())
        self.event_type = event_data.get('event_type', 'UNKNOWN')
        self.severity = event_data.get('severity', 'INFO')
        self.user_id = event_data.get('user_id', '')
        self.session_id = event_data.get('session_id', '')
        self.client_ip = event_data.get('client_ip', '')
        self.resource = event_data.get('resource', '')
        self.action = event_data.get('action', '')
        self.result = event_data.get('result', '')
        self.details = event_data.get('details', {})
        self.risk_score = event_data.get('risk_score', 0)
        self.policy_applied = event_data.get('policy_applied', '')
        self.hash = self._generate_hash()
    
    def _generate_hash(self) -> str:
        """Genera hash del evento para integridad"""
        event_str = json.dumps(self.__dict__, sort_keys=True, default=str)
        return hashlib.sha256(event_str.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convierte el evento a diccionario"""
        return {
            'event_id': self.event_id,
            'timestamp': self.timestamp,
            'event_type': self.event_type,
            'severity': self.severity,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'client_ip': self.client_ip,
            'resource': self.resource,
            'action': self.action,
            'result': self.result,
            'details': self.details,
            'risk_score': self.risk_score,
            'policy_applied': self.policy_applied,
            'hash': self.hash
        }
    
    def to_json(self) -> str:
        """Convierte el evento a JSON"""
        return json.dumps(self.to_dict(), default=str)

class AuditLogger:
    """Sistema principal de auditoría"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Inicializar base de datos
        self._init_database()
        
        # Configuración de encriptación
        self.encryption_key = Fernet.generate_key()
        self.cipher_suite = Fernet(self.encryption_key)
        
        # Configuración de retención
        self.retention_days = config.get('retention_days', 2555)  # 7 años por defecto
        self.compression_enabled = config.get('compression_enabled', True)
        self.batch_size = config.get('batch_size', 100)
        self.flush_interval = config.get('flush_interval', 60)  # segundos
        
        # Buffer de eventos
        self.event_buffer: List[AuditEvent] = []
        self.buffer_lock = threading.Lock()
        
        # Estadísticas
        self.total_events = 0
        self.compressed_size = 0
        self.original_size = 0
        
        # Iniciar workers
        self._start_background_workers()
    
    def _init_database(self):
        """Inicializa base de datos SQLite"""
        try:
            self.db_conn = sqlite3.connect(
                self.config.get('db_path', 'data/audit_logger.db'),
                check_same_thread=False
            )
            cursor = self.db_conn.cursor()
            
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
            
            self.db_conn.commit()
            logger.info("Base de datos del Audit Logger inicializada")
            
        except Exception as e:
            logger.error(f"Error inicializando base de datos: {e}")
            raise
    
    def log_event(self, event_data: Dict[str, Any]) -> str:
        """Registra un evento de auditoría"""
        start_time = time.time()
        
        try:
            # Crear evento
            event = AuditEvent(event_data)
            
            # Agregar al buffer
            with self.buffer_lock:
                self.event_buffer.append(event)
                
                # Verificar si necesitamos hacer flush
                if len(self.event_buffer) >= self.batch_size:
                    self._flush_buffer()
            
            # Actualizar métricas
            AUDIT_EVENTS.labels(event_type=event.event_type, severity=event.severity).inc()
            
            duration = time.time() - start_time
            AUDIT_PROCESSING_TIME.observe(duration)
            
            logger.debug(f"Evento de auditoría registrado: {event.event_type}")
            
            return event.event_id
            
        except Exception as e:
            logger.error(f"Error registrando evento de auditoría: {e}")
            return ""
    
    def _flush_buffer(self):
        """Envía eventos del buffer a la base de datos"""
        if not self.event_buffer:
            return
        
        try:
            events_to_flush = self.event_buffer.copy()
            self.event_buffer.clear()
            
            cursor = self.db_conn.cursor()
            
            for event in events_to_flush:
                # Comprimir detalles si está habilitado
                details_json = event.to_json()
                if self.compression_enabled:
                    compressed_details = self._compress_data(details_json)
                    details_stored = base64.b64encode(compressed_details).decode()
                    compressed = True
                else:
                    details_stored = details_json
                    compressed = False
                
                # Encriptar detalles sensibles
                encrypted_details = self._encrypt_data(details_stored)
                details_final = base64.b64encode(encrypted_details).decode()
                
                # Insertar en base de datos
                cursor.execute('''
                    INSERT INTO audit_events 
                    (event_id, timestamp, event_type, severity, user_id, session_id,
                     client_ip, resource, action, result, details, risk_score,
                     policy_applied, hash, compressed, encrypted)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    event.event_id,
                    event.timestamp,
                    event.event_type,
                    event.severity,
                    event.user_id,
                    event.session_id,
                    event.client_ip,
                    event.resource,
                    event.action,
                    event.result,
                    details_final,
                    event.risk_score,
                    event.policy_applied,
                    event.hash,
                    compressed,
                    True
                ))
            
            self.db_conn.commit()
            
            # Actualizar estadísticas
            self.total_events += len(events_to_flush)
            self._update_statistics()
            
            logger.debug(f"Buffer flushed: {len(events_to_flush)} eventos")
            
        except Exception as e:
            logger.error(f"Error flushing buffer: {e}")
            # Reintentar agregar eventos al buffer
            with self.buffer_lock:
                self.event_buffer.extend(events_to_flush)
    
    def _compress_data(self, data: str) -> bytes:
        """Comprime datos usando gzip"""
        try:
            compressed = gzip.compress(data.encode('utf-8'))
            self.compressed_size += len(compressed)
            self.original_size += len(data.encode('utf-8'))
            return compressed
        except Exception as e:
            logger.error(f"Error comprimiendo datos: {e}")
            return data.encode('utf-8')
    
    def _encrypt_data(self, data: str) -> bytes:
        """Encripta datos usando Fernet"""
        try:
            return self.cipher_suite.encrypt(data.encode('utf-8'))
        except Exception as e:
            logger.error(f"Error encriptando datos: {e}")
            return data.encode('utf-8')
    
    def _decrypt_data(self, encrypted_data: bytes) -> str:
        """Desencripta datos usando Fernet"""
        try:
            return self.cipher_suite.decrypt(encrypted_data).decode('utf-8')
        except Exception as e:
            logger.error(f"Error desencriptando datos: {e}")
            return ""
    
    def _decompress_data(self, compressed_data: bytes) -> str:
        """Descomprime datos usando gzip"""
        try:
            return gzip.decompress(compressed_data).decode('utf-8')
        except Exception as e:
            logger.error(f"Error descomprimiendo datos: {e}")
            return ""
    
    def _update_statistics(self):
        """Actualiza estadísticas del sistema"""
        try:
            cursor = self.db_conn.cursor()
            
            # Calcular ratio de compresión
            if self.original_size > 0:
                compression_ratio = self.compressed_size / self.original_size
                AUDIT_COMPRESSION_RATIO.set(compression_ratio)
            
            # Actualizar tamaño de almacenamiento
            cursor.execute('SELECT COUNT(*) FROM audit_events')
            total_events = cursor.fetchone()[0]
            
            # Calcular tamaño aproximado
            estimated_size = total_events * 1024  # 1KB por evento aproximado
            AUDIT_STORAGE_SIZE.set(estimated_size)
            
            # Guardar estadísticas en base de datos
            stats = [
                ('total_events', str(total_events)),
                ('compression_ratio', str(compression_ratio if self.original_size > 0 else 0)),
                ('storage_size_bytes', str(estimated_size)),
                ('last_updated', datetime.now(timezone.utc).isoformat())
            ]
            
            for stat_name, stat_value in stats:
                cursor.execute('''
                    INSERT OR REPLACE INTO audit_stats (id, stat_name, stat_value, updated_at)
                    VALUES (?, ?, ?, ?)
                ''', (
                    str(uuid.uuid4()),
                    stat_name,
                    stat_value,
                    datetime.now(timezone.utc).isoformat()
                ))
            
            self.db_conn.commit()
            
        except Exception as e:
            logger.error(f"Error actualizando estadísticas: {e}")
    
    def _start_background_workers(self):
        """Inicia workers en background"""
        # Worker de flush automático
        def flush_worker():
            while True:
                try:
                    time.sleep(self.flush_interval)
                    with self.buffer_lock:
                        if self.event_buffer:
                            self._flush_buffer()
                except Exception as e:
                    logger.error(f"Error en flush worker: {e}")
        
        # Worker de limpieza de eventos antiguos
        def cleanup_worker():
            while True:
                try:
                    time.sleep(3600)  # Cada hora
                    self._cleanup_old_events()
                except Exception as e:
                    logger.error(f"Error en cleanup worker: {e}")
        
        # Iniciar workers
        flush_thread = threading.Thread(target=flush_worker, daemon=True)
        cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
        
        flush_thread.start()
        cleanup_thread.start()
        
        logger.info("Workers de background iniciados")
    
    def _cleanup_old_events(self):
        """Limpia eventos antiguos según política de retención"""
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=self.retention_days)
            cutoff_str = cutoff_date.isoformat()
            
            cursor = self.db_conn.cursor()
            
            # Contar eventos a eliminar
            cursor.execute('''
                SELECT COUNT(*) FROM audit_events 
                WHERE timestamp < ?
            ''', (cutoff_str,))
            
            events_to_delete = cursor.fetchone()[0]
            
            if events_to_delete > 0:
                # Eliminar eventos antiguos
                cursor.execute('''
                    DELETE FROM audit_events 
                    WHERE timestamp < ?
                ''', (cutoff_str,))
                
                self.db_conn.commit()
                
                logger.info(f"Limpieza: {events_to_delete} eventos antiguos eliminados")
                
                # Actualizar estadísticas
                self._update_statistics()
        
        except Exception as e:
            logger.error(f"Error en limpieza de eventos: {e}")
    
    def search_events(self, filters: Dict[str, Any], limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Busca eventos según filtros"""
        try:
            cursor = self.db_conn.cursor()
            
            # Construir query base
            query = "SELECT * FROM audit_events WHERE 1=1"
            params = []
            
            # Aplicar filtros
            if filters.get('user_id'):
                query += " AND user_id = ?"
                params.append(filters['user_id'])
            
            if filters.get('event_type'):
                query += " AND event_type = ?"
                params.append(filters['event_type'])
            
            if filters.get('severity'):
                query += " AND severity = ?"
                params.append(filters['severity'])
            
            if filters.get('start_date'):
                query += " AND timestamp >= ?"
                params.append(filters['start_date'])
            
            if filters.get('end_date'):
                query += " AND timestamp <= ?"
                params.append(filters['end_date'])
            
            if filters.get('client_ip'):
                query += " AND client_ip = ?"
                params.append(filters['client_ip'])
            
            # Ordenar por timestamp descendente
            query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            # Ejecutar query
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Convertir a eventos
            events = []
            for row in rows:
                event_dict = {
                    'event_id': row[0],
                    'timestamp': row[1],
                    'event_type': row[2],
                    'severity': row[3],
                    'user_id': row[4],
                    'session_id': row[5],
                    'client_ip': row[6],
                    'resource': row[7],
                    'action': row[8],
                    'result': row[9],
                    'details': row[10],
                    'risk_score': row[11],
                    'policy_applied': row[12],
                    'hash': row[13],
                    'compressed': row[14],
                    'encrypted': row[15]
                }
                
                # Desencriptar y descomprimir detalles si es necesario
                if event_dict['encrypted'] and event_dict['details']:
                    try:
                        encrypted_bytes = base64.b64decode(event_dict['details'])
                        decrypted_data = self._decrypt_data(encrypted_bytes)
                        
                        if event_dict['compressed']:
                            compressed_bytes = base64.b64decode(decrypted_data)
                            event_dict['details'] = self._decompress_data(compressed_bytes)
                        else:
                            event_dict['details'] = decrypted_data
                    except Exception as e:
                        logger.error(f"Error procesando detalles del evento: {e}")
                        event_dict['details'] = "Error procesando detalles"
                
                events.append(event_dict)
            
            return events
            
        except Exception as e:
            logger.error(f"Error buscando eventos: {e}")
            return []
    
    def get_event_statistics(self, time_range: str = '24h') -> Dict[str, Any]:
        """Obtiene estadísticas de eventos en un rango de tiempo"""
        try:
            cursor = self.db_conn.cursor()
            
            # Calcular fecha de inicio
            now = datetime.now(timezone.utc)
            if time_range == '1h':
                start_time = now - timedelta(hours=1)
            elif time_range == '24h':
                start_time = now - timedelta(days=1)
            elif time_range == '7d':
                start_time = now - timedelta(days=7)
            elif time_range == '30d':
                start_time = now - timedelta(days=30)
            else:
                start_time = now - timedelta(days=1)
            
            start_str = start_time.isoformat()
            
            # Eventos por tipo
            cursor.execute('''
                SELECT event_type, COUNT(*) FROM audit_events 
                WHERE timestamp >= ?
                GROUP BY event_type
            ''', (start_str,))
            events_by_type = dict(cursor.fetchall())
            
            # Eventos por severidad
            cursor.execute('''
                SELECT severity, COUNT(*) FROM audit_events 
                WHERE timestamp >= ?
                GROUP BY severity
            ''', (start_str,))
            events_by_severity = dict(cursor.fetchall())
            
            # Eventos por usuario
            cursor.execute('''
                SELECT user_id, COUNT(*) FROM audit_events 
                WHERE timestamp >= ? AND user_id IS NOT NULL
                GROUP BY user_id
                ORDER BY COUNT(*) DESC
                LIMIT 10
            ''', (start_str,))
            events_by_user = dict(cursor.fetchall())
            
            # Total de eventos
            cursor.execute('''
                SELECT COUNT(*) FROM audit_events 
                WHERE timestamp >= ?
            ''', (start_str,))
            total_events = cursor.fetchone()[0]
            
            return {
                'time_range': time_range,
                'start_time': start_str,
                'end_time': now.isoformat(),
                'total_events': total_events,
                'events_by_type': events_by_type,
                'events_by_severity': events_by_severity,
                'top_users': events_by_user
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            return {}

class AuditLoggerHandler(BaseHTTPRequestHandler):
    """Handler HTTP para el Audit Logger"""
    
    def __init__(self, *args, audit_logger: AuditLogger, **kwargs):
        self.audit_logger = audit_logger
        super().__init__(*args, **kwargs)
    
    def do_POST(self):
        """Maneja requests POST para logging de eventos"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            if not post_data:
                self.send_error(400, "No data provided")
                return
            
            event_data = json.loads(post_data.decode())
            
            # Log del evento
            event_id = self.audit_logger.log_event(event_data)
            
            result = {
                'success': True,
                'event_id': event_id,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            # Responder
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            self.wfile.write(json.dumps(result).encode())
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            logger.error(f"Error en Audit Logger handler: {e}")
            self.send_error(500, "Internal Server Error")
    
    def do_GET(self):
        """Maneja requests GET para información del sistema"""
        if self.path == "/health":
            self._handle_health_check()
        elif self.path.startswith("/search"):
            self._handle_search()
        elif self.path.startswith("/stats"):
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
            "service": "ztna-audit-logger",
            "version": "1.0.0",
            "total_events": self.audit_logger.total_events,
            "buffer_size": len(self.audit_logger.event_buffer)
        }
        
        self.wfile.write(json.dumps(health_status).encode())
    
    def _handle_search(self):
        """Endpoint de búsqueda de eventos"""
        try:
            # Parsear parámetros de query
            from urllib.parse import urlparse, parse_qs
            parsed_url = urlparse(self.path)
            query_params = parse_qs(parsed_url.query)
            
            # Construir filtros
            filters = {}
            for key, values in query_params.items():
                if values:
                    filters[key] = values[0]
            
            # Parámetros de paginación
            limit = int(filters.get('limit', 100))
            offset = int(filters.get('offset', 0))
            
            # Buscar eventos
            events = self.audit_logger.search_events(filters, limit, offset)
            
            response = {
                "events": events,
                "total": len(events),
                "filters": filters,
                "limit": limit,
                "offset": offset
            }
            
            # Responder
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            logger.error(f"Error en búsqueda: {e}")
            self.send_error(500, "Error en búsqueda")
    
    def _handle_statistics(self):
        """Endpoint de estadísticas"""
        try:
            # Parsear parámetros de query
            from urllib.parse import urlparse, parse_qs
            parsed_url = urlparse(self.path)
            query_params = parse_qs(parsed_url.query)
            
            time_range = query_params.get('range', ['24h'])[0]
            
            # Obtener estadísticas
            stats = self.audit_logger.get_event_statistics(time_range)
            
            # Responder
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            self.wfile.write(json.dumps(stats).encode())
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {e}")
            self.send_error(500, "Error obteniendo estadísticas")
    
    def _handle_metrics(self):
        """Endpoint de métricas Prometheus"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        
        metrics = prometheus_client.generate_latest()
        self.wfile.write(metrics)

def main():
    """Función principal del Audit Logger"""
    try:
        # Configuración
        config = {
            'db_path': 'data/audit_logger.db',
            'retention_days': 2555,
            'compression_enabled': True,
            'batch_size': 100,
            'flush_interval': 60
        }
        
        # Crear Audit Logger
        audit_logger = AuditLogger(config)
        
        # Configurar servidor
        host = "0.0.0.0"
        port = 8004
        
        # Crear servidor HTTP con Audit Logger
        class HandlerWithLogger(AuditLoggerHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, audit_logger=audit_logger, **kwargs)
        
        server = HTTPServer((host, port), HandlerWithLogger)
        
        logger.info(f"Audit Logger iniciando en {host}:{port}")
        
        # Iniciar métricas Prometheus
        prometheus_client.start_http_server(9094)
        logger.info("Métricas Prometheus iniciadas en puerto 9094")
        
        # Ejecutar servidor
        server.serve_forever()
        
    except KeyboardInterrupt:
        logger.info("Audit Logger detenido por el usuario")
    except Exception as e:
        logger.error(f"Error fatal en Audit Logger: {e}")
        raise

if __name__ == "__main__":
    main()
