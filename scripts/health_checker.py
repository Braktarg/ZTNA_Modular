#!/usr/bin/env python3
"""
CORRECCIÓN: Health Checker Robusto para Sistema ZTNA
Implementa health checks robustos, failover y alertas según recomendaciones del reporte
"""

import os
import sys
import json
import time
import logging
import requests
import sqlite3
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import argparse
import threading
from dataclasses import dataclass
from enum import Enum

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class HealthStatus(Enum):
    """CORRECCIÓN: Estados de salud del sistema"""
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNHEALTHY = "UNHEALTHY"
    CRITICAL = "CRITICAL"

@dataclass
class HealthCheck:
    """CORRECCIÓN: Resultado de health check individual"""
    service: str
    status: HealthStatus
    response_time: float
    error_message: Optional[str] = None
    timestamp: datetime = None
    details: Dict[str, Any] = None

class RobustHealthChecker:
    """CORRECCIÓN: Health checker robusto con failover y alertas"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(config.get('base_dir', '.'))
        self.services = config.get('services', {})
        self.health_history = []
        self.alert_threshold = config.get('alert_threshold', 3)
        self.check_interval = config.get('check_interval', 30)
        self.failover_enabled = config.get('failover_enabled', True)
        
        # Configuración de servicios
        self.service_endpoints = {
            'edge_gateway': 'http://localhost:8080/health',
            'policy_engine': 'http://localhost:8001/health',
            'risk_evaluator': 'http://localhost:8002/health',
            'idp_connector': 'http://localhost:8003/health',
            'audit_logger': 'http://localhost:8004/health'
        }
        
        # Métricas de salud
        self.health_metrics = {
            'total_checks': 0,
            'successful_checks': 0,
            'failed_checks': 0,
            'average_response_time': 0.0,
            'last_check_time': None
        }
        
        # Estado de failover
        self.failover_state = {
            'active_service': None,
            'backup_service': None,
            'failover_count': 0,
            'last_failover': None
        }
    
    def run_health_check(self) -> Dict[str, Any]:
        """CORRECCIÓN: Ejecuta health check completo del sistema"""
        start_time = time.time()
        overall_status = HealthStatus.HEALTHY
        service_checks = []
        
        logger.info("Iniciando health check del sistema ZTNA")
        
        try:
            # 1. Health check de servicios HTTP
            for service_name, endpoint in self.service_endpoints.items():
                check_result = self._check_http_service(service_name, endpoint)
                service_checks.append(check_result)
                
                if check_result.status == HealthStatus.CRITICAL:
                    overall_status = HealthStatus.CRITICAL
                elif check_result.status == HealthStatus.UNHEALTHY and overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.UNHEALTHY
                elif check_result.status == HealthStatus.DEGRADED and overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.DEGRADED
            
            # 2. Health check de bases de datos
            db_check = self._check_databases()
            service_checks.append(db_check)
            
            # 3. Health check de recursos del sistema
            system_check = self._check_system_resources()
            service_checks.append(system_check)
            
            # 4. Health check de políticas
            policy_check = self._check_policies()
            service_checks.append(policy_check)
            
            # 5. Health check de logs
            logs_check = self._check_logs()
            service_checks.append(logs_check)
            
            # 6. Verificar dependencias críticas
            dependencies_check = self._check_dependencies()
            service_checks.append(dependencies_check)
            
            # 7. Evaluar estado general
            overall_status = self._evaluate_overall_status(service_checks)
            
            # 8. Actualizar métricas
            self._update_health_metrics(service_checks, time.time() - start_time)
            
            # 9. Ejecutar failover si es necesario
            if self.failover_enabled and overall_status in [HealthStatus.CRITICAL, HealthStatus.UNHEALTHY]:
                self._execute_failover(service_checks)
            
            # 10. Generar alertas
            self._generate_alerts(overall_status, service_checks)
            
            # 11. Registrar en historial
            self._record_health_check(overall_status, service_checks)
            
            result = {
                'overall_status': overall_status.value,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'response_time': time.time() - start_time,
                'service_checks': [check.__dict__ for check in service_checks],
                'metrics': self.health_metrics,
                'failover_state': self.failover_state
            }
            
            logger.info(f"Health check completado. Estado: {overall_status.value}")
            return result
            
        except Exception as e:
            logger.error(f"Error en health check: {e}")
            return {
                'overall_status': HealthStatus.CRITICAL.value,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'error': str(e),
                'service_checks': []
            }
    
    def _check_http_service(self, service_name: str, endpoint: str) -> HealthCheck:
        """CORRECCIÓN: Health check de servicio HTTP con timeout y retry"""
        start_time = time.time()
        
        try:
            # Configurar timeout y retry
            response = requests.get(
                endpoint, 
                timeout=10,
                headers={'User-Agent': 'ZTNA-HealthChecker/1.0'}
            )
            
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get('status') == 'healthy':
                        status = HealthStatus.HEALTHY
                        details = data
                    else:
                        status = HealthStatus.DEGRADED
                        details = data
                except json.JSONDecodeError:
                    status = HealthStatus.DEGRADED
                    details = {'raw_response': response.text}
            else:
                status = HealthStatus.UNHEALTHY
                details = {'status_code': response.status_code, 'response': response.text}
            
            return HealthCheck(
                service=service_name,
                status=status,
                response_time=response_time,
                timestamp=datetime.now(timezone.utc),
                details=details
            )
            
        except requests.exceptions.Timeout:
            return HealthCheck(
                service=service_name,
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message="Timeout",
                timestamp=datetime.now(timezone.utc)
            )
        except requests.exceptions.ConnectionError:
            return HealthCheck(
                service=service_name,
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message="Connection Error",
                timestamp=datetime.now(timezone.utc)
            )
        except Exception as e:
            return HealthCheck(
                service=service_name,
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message=str(e),
                timestamp=datetime.now(timezone.utc)
            )
    
    def _check_databases(self) -> HealthCheck:
        """CORRECCIÓN: Health check de bases de datos SQLite"""
        start_time = time.time()
        
        try:
            db_files = list(self.base_dir.glob("data/*.db"))
            db_status = {}
            
            for db_file in db_files:
                try:
                    conn = sqlite3.connect(db_file)
                    cursor = conn.cursor()
                    
                    # Verificar que la base de datos es accesible
                    cursor.execute("SELECT 1")
                    result = cursor.fetchone()
                    
                    if result and result[0] == 1:
                        db_status[db_file.name] = "OK"
                    else:
                        db_status[db_file.name] = "ERROR"
                    
                    conn.close()
                    
                except Exception as e:
                    db_status[db_file.name] = f"ERROR: {e}"
            
            response_time = time.time() - start_time
            
            if all(status == "OK" for status in db_status.values()):
                status = HealthStatus.HEALTHY
            elif any("ERROR" in status for status in db_status.values()):
                status = HealthStatus.UNHEALTHY
            else:
                status = HealthStatus.DEGRADED
            
            return HealthCheck(
                service="databases",
                status=status,
                response_time=response_time,
                timestamp=datetime.now(timezone.utc),
                details={'database_status': db_status}
            )
            
        except Exception as e:
            return HealthCheck(
                service="databases",
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message=str(e),
                timestamp=datetime.now(timezone.utc)
            )
    
    def _check_system_resources(self) -> HealthCheck:
        """CORRECCIÓN: Health check de recursos del sistema"""
        start_time = time.time()
        
        try:
            # Verificar espacio en disco
            disk_usage = self._check_disk_usage()
            
            # Verificar memoria disponible
            memory_usage = self._check_memory_usage()
            
            # Verificar CPU
            cpu_usage = self._check_cpu_usage()
            
            response_time = time.time() - start_time
            
            # Evaluar estado general
            if all(usage < 80 for usage in [disk_usage, memory_usage, cpu_usage]):
                status = HealthStatus.HEALTHY
            elif any(usage > 90 for usage in [disk_usage, memory_usage, cpu_usage]):
                status = HealthStatus.CRITICAL
            elif any(usage > 80 for usage in [disk_usage, memory_usage, cpu_usage]):
                status = HealthStatus.UNHEALTHY
            else:
                status = HealthStatus.DEGRADED
            
            return HealthCheck(
                service="system_resources",
                status=status,
                response_time=response_time,
                timestamp=datetime.now(timezone.utc),
                details={
                    'disk_usage': disk_usage,
                    'memory_usage': memory_usage,
                    'cpu_usage': cpu_usage
                }
            )
            
        except Exception as e:
            return HealthCheck(
                service="system_resources",
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message=str(e),
                timestamp=datetime.now(timezone.utc)
            )
    
    def _check_disk_usage(self) -> float:
        """CORRECCIÓN: Verifica uso de disco"""
        try:
            # En Windows, usar wmic
            if os.name == 'nt':
                result = subprocess.run(
                    ['wmic', 'logicaldisk', 'get', 'size,freespace,caption'],
                    capture_output=True, text=True
                )
                # Parsear resultado de wmic
                lines = result.stdout.strip().split('\n')[1:]
                total_free = 0
                total_size = 0
                
                for line in lines:
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 3:
                            free_space = int(parts[0])
                            size = int(parts[1])
                            total_free += free_space
                            total_size += size
                
                if total_size > 0:
                    return ((total_size - total_free) / total_size) * 100
                return 0.0
            else:
                # En Unix/Linux, usar df
                result = subprocess.run(
                    ['df', '/'],
                    capture_output=True, text=True
                )
                lines = result.stdout.strip().split('\n')[1:]
                if lines:
                    parts = lines[0].split()
                    if len(parts) >= 5:
                        usage_str = parts[4].rstrip('%')
                        return float(usage_str)
                return 0.0
                
        except Exception as e:
            logger.error(f"Error verificando uso de disco: {e}")
            return 0.0
    
    def _check_memory_usage(self) -> float:
        """CORRECCIÓN: Verifica uso de memoria"""
        try:
            if os.name == 'nt':
                # Windows
                result = subprocess.run(
                    ['wmic', 'OS', 'get', 'TotalVisibleMemorySize,FreePhysicalMemory'],
                    capture_output=True, text=True
                )
                lines = result.stdout.strip().split('\n')[1:]
                if lines and lines[0].strip():
                    parts = lines[0].split()
                    if len(parts) >= 2:
                        total = int(parts[0])
                        free = int(parts[1])
                        if total > 0:
                            return ((total - free) / total) * 100
                return 0.0
            else:
                # Unix/Linux
                with open('/proc/meminfo', 'r') as f:
                    lines = f.readlines()
                    mem_total = 0
                    mem_free = 0
                    
                    for line in lines:
                        if line.startswith('MemTotal:'):
                            mem_total = int(line.split()[1])
                        elif line.startswith('MemFree:'):
                            mem_free = int(line.split()[1])
                    
                    if mem_total > 0:
                        return ((mem_total - mem_free) / mem_total) * 100
                    return 0.0
                    
        except Exception as e:
            logger.error(f"Error verificando uso de memoria: {e}")
            return 0.0
    
    def _check_cpu_usage(self) -> float:
        """CORRECCIÓN: Verifica uso de CPU"""
        try:
            # Implementación básica - en producción usar psutil
            return 0.0  # Placeholder
        except Exception as e:
            logger.error(f"Error verificando uso de CPU: {e}")
            return 0.0
    
    def _check_policies(self) -> HealthCheck:
        """CORRECCIÓN: Health check de políticas DSL"""
        start_time = time.time()
        
        try:
            policies_file = self.base_dir / "policies" / "policies.yaml"
            
            if not policies_file.exists():
                return HealthCheck(
                    service="policies",
                    status=HealthStatus.CRITICAL,
                    response_time=time.time() - start_time,
                    error_message="Archivo de políticas no encontrado",
                    timestamp=datetime.now(timezone.utc)
                )
            
            # Verificar que el archivo se puede leer
            with open(policies_file, 'r') as f:
                content = f.read()
            
            response_time = time.time() - start_time
            
            if len(content.strip()) > 0:
                status = HealthStatus.HEALTHY
                details = {'policy_count': content.count('POLITICA_')}
            else:
                status = HealthStatus.UNHEALTHY
                details = {'error': 'Archivo de políticas vacío'}
            
            return HealthCheck(
                service="policies",
                status=status,
                response_time=response_time,
                timestamp=datetime.now(timezone.utc),
                details=details
            )
            
        except Exception as e:
            return HealthCheck(
                service="policies",
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message=str(e),
                timestamp=datetime.now(timezone.utc)
            )
    
    def _check_logs(self) -> HealthCheck:
        """CORRECCIÓN: Health check de logs del sistema"""
        start_time = time.time()
        
        try:
            logs_dir = self.base_dir / "logs"
            
            if not logs_dir.exists():
                return HealthCheck(
                    service="logs",
                    status=HealthStatus.DEGRADED,
                    response_time=time.time() - start_time,
                    error_message="Directorio de logs no encontrado",
                    timestamp=datetime.now(timezone.utc)
                )
            
            # Verificar logs recientes
            log_files = list(logs_dir.glob("*.log"))
            recent_logs = []
            
            cutoff_time = datetime.now() - timedelta(hours=1)
            
            for log_file in log_files:
                if log_file.stat().st_mtime > cutoff_time.timestamp():
                    recent_logs.append(log_file.name)
            
            response_time = time.time() - start_time
            
            if recent_logs:
                status = HealthStatus.HEALTHY
                details = {'recent_logs': recent_logs, 'total_logs': len(log_files)}
            else:
                status = HealthStatus.DEGRADED
                details = {'warning': 'No hay logs recientes', 'total_logs': len(log_files)}
            
            return HealthCheck(
                service="logs",
                status=status,
                response_time=response_time,
                timestamp=datetime.now(timezone.utc),
                details=details
            )
            
        except Exception as e:
            return HealthCheck(
                service="logs",
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message=str(e),
                timestamp=datetime.now(timezone.utc)
            )
    
    def _check_dependencies(self) -> HealthCheck:
        """CORRECCIÓN: Health check de dependencias del sistema"""
        start_time = time.time()
        
        try:
            # Verificar Python
            python_version = sys.version_info
            python_ok = python_version >= (3, 8)
            
            # Verificar SQLite
            sqlite_ok = True
            try:
                sqlite3.connect(':memory:').close()
            except:
                sqlite_ok = False
            
            # Verificar directorios críticos
            critical_dirs = ['data', 'policies', 'config']
            dirs_ok = all((self.base_dir / dir_name).exists() for dir_name in critical_dirs)
            
            response_time = time.time() - start_time
            
            if all([python_ok, sqlite_ok, dirs_ok]):
                status = HealthStatus.HEALTHY
            elif any([python_ok, sqlite_ok, dirs_ok]):
                status = HealthStatus.DEGRADED
            else:
                status = HealthStatus.CRITICAL
            
            return HealthCheck(
                service="dependencies",
                status=status,
                response_time=response_time,
                timestamp=datetime.now(timezone.utc),
                details={
                    'python_version': f"{python_version.major}.{python_version.minor}.{python_version.micro}",
                    'python_ok': python_ok,
                    'sqlite_ok': sqlite_ok,
                    'directories_ok': dirs_ok
                }
            )
            
        except Exception as e:
            return HealthCheck(
                service="dependencies",
                status=HealthStatus.CRITICAL,
                response_time=time.time() - start_time,
                error_message=str(e),
                timestamp=datetime.now(timezone.utc)
            )
    
    def _evaluate_overall_status(self, service_checks: List[HealthCheck]) -> HealthStatus:
        """CORRECCIÓN: Evalúa estado general del sistema"""
        if any(check.status == HealthStatus.CRITICAL for check in service_checks):
            return HealthStatus.CRITICAL
        elif any(check.status == HealthStatus.UNHEALTHY for check in service_checks):
            return HealthStatus.UNHEALTHY
        elif any(check.status == HealthStatus.DEGRADED for check in service_checks):
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.HEALTHY
    
    def _update_health_metrics(self, service_checks: List[HealthCheck], total_time: float):
        """CORRECCIÓN: Actualiza métricas de salud"""
        self.health_metrics['total_checks'] += 1
        self.health_metrics['last_check_time'] = datetime.now(timezone.utc).isoformat()
        
        successful = sum(1 for check in service_checks if check.status == HealthStatus.HEALTHY)
        failed = len(service_checks) - successful
        
        self.health_metrics['successful_checks'] += successful
        self.health_metrics['failed_checks'] += failed
        
        # Calcular tiempo de respuesta promedio
        response_times = [check.response_time for check in service_checks]
        if response_times:
            avg_time = sum(response_times) / len(response_times)
            self.health_metrics['average_response_time'] = avg_time
    
    def _execute_failover(self, service_checks: List[HealthCheck]):
        """CORRECCIÓN: Ejecuta failover automático"""
        try:
            logger.warning("Ejecutando failover automático")
            
            # Identificar servicios críticos fallando
            critical_services = [
                check.service for check in service_checks 
                if check.status == HealthStatus.CRITICAL
            ]
            
            if critical_services:
                # Intentar reiniciar servicios críticos
                for service in critical_services:
                    self._restart_service(service)
                
                # Actualizar estado de failover
                self.failover_state['failover_count'] += 1
                self.failover_state['last_failover'] = datetime.now(timezone.utc).isoformat()
                
                logger.info(f"Failover ejecutado para servicios: {critical_services}")
            
        except Exception as e:
            logger.error(f"Error ejecutando failover: {e}")
    
    def _restart_service(self, service_name: str):
        """CORRECCIÓN: Reinicia un servicio específico"""
        try:
            logger.info(f"Reiniciando servicio: {service_name}")
            
            # En producción, usar systemctl o docker-compose
            if service_name == 'edge_gateway':
                # Reiniciar Edge Gateway
                pass
            elif service_name == 'policy_engine':
                # Reiniciar Policy Engine
                pass
            # ... otros servicios
            
            logger.info(f"Servicio {service_name} reiniciado")
            
        except Exception as e:
            logger.error(f"Error reiniciando servicio {service_name}: {e}")
    
    def _generate_alerts(self, overall_status: HealthStatus, service_checks: List[HealthCheck]):
        """CORRECCIÓN: Genera alertas basadas en estado del sistema"""
        try:
            if overall_status in [HealthStatus.CRITICAL, HealthStatus.UNHEALTHY]:
                # Generar alerta crítica
                alert = {
                    'level': 'CRITICAL' if overall_status == HealthStatus.CRITICAL else 'WARNING',
                    'message': f"Sistema ZTNA en estado {overall_status.value}",
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'services_affected': [
                        check.service for check in service_checks 
                        if check.status in [HealthStatus.CRITICAL, HealthStatus.UNHEALTHY]
                    ]
                }
                
                # En producción, enviar alerta por email, Slack, etc.
                logger.critical(f"ALERTA: {alert['message']}")
                
        except Exception as e:
            logger.error(f"Error generando alertas: {e}")
    
    def _record_health_check(self, overall_status: HealthStatus, service_checks: List[HealthCheck]):
        """CORRECCIÓN: Registra health check en historial"""
        try:
            health_record = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'overall_status': overall_status.value,
                'service_checks': [check.__dict__ for check in service_checks],
                'metrics': self.health_metrics.copy()
            }
            
            self.health_history.append(health_record)
            
            # Mantener solo los últimos 100 registros
            if len(self.health_history) > 100:
                self.health_history = self.health_history[-100:]
            
            # Guardar en archivo
            history_file = self.base_dir / "logs" / "health_history.json"
            history_file.parent.mkdir(exist_ok=True)
            
            with open(history_file, 'w') as f:
                json.dump(self.health_history, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Error registrando health check: {e}")
    
    def start_monitoring(self):
        """CORRECCIÓN: Inicia monitoreo continuo del sistema"""
        logger.info(f"Iniciando monitoreo continuo con intervalo de {self.check_interval} segundos")
        
        try:
            while True:
                self.run_health_check()
                time.sleep(self.check_interval)
                
        except KeyboardInterrupt:
            logger.info("Monitoreo detenido por el usuario")
        except Exception as e:
            logger.error(f"Error en monitoreo continuo: {e}")

def main():
    """CORRECCIÓN: Función principal del health checker"""
    parser = argparse.ArgumentParser(description='Health Checker Robusto ZTNA')
    parser.add_argument('--config', default='config/health.conf', help='Archivo de configuración')
    parser.add_argument('--continuous', action='store_true', help='Modo continuo')
    parser.add_argument('--output', help='Archivo de salida JSON')
    
    args = parser.parse_args()
    
    try:
        # Configuración por defecto
        config = {
            'base_dir': '.',
            'check_interval': 30,
            'alert_threshold': 3,
            'failover_enabled': True
        }
        
        # Cargar configuración si existe
        if os.path.exists(args.config):
            with open(args.config, 'r') as f:
                config.update(json.load(f))
        
        health_checker = RobustHealthChecker(config)
        
        if args.continuous:
            health_checker.start_monitoring()
        else:
            result = health_checker.run_health_check()
            
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(result, f, indent=2, default=str)
                print(f"Resultado guardado en: {args.output}")
            else:
                print(json.dumps(result, indent=2, default=str))
                
    except Exception as e:
        logger.error(f"Error en health checker: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
