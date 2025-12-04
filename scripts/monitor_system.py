#!/usr/bin/env python3
"""
Script de Monitoreo del Sistema ZTNA Modular
Versión: 1.0

Este script monitorea el estado y rendimiento del sistema ZTNA:
- Estado de salud de todos los módulos
- Métricas de rendimiento
- Alertas de sistema
- Logs de auditoría
- Estadísticas de uso
"""

import os
import sys
import time
import json
import sqlite3
import requests
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

@dataclass
class ModuleStatus:
    """Estado de un módulo del sistema"""
    name: str
    status: str  # 'healthy', 'warning', 'error', 'unknown'
    response_time: float
    last_check: datetime
    uptime: Optional[str] = None
    version: Optional[str] = None
    memory_usage: Optional[float] = None
    cpu_usage: Optional[float] = None

@dataclass
class SystemMetrics:
    """Métricas del sistema completo"""
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time: float
    active_sessions: int
    risk_evaluations: int
    policy_decisions: int
    audit_events: int

class ZTNASystemMonitor:
    """Monitor del sistema ZTNA"""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent
        self.modules = {
            "edge_gateway": {"port": 8080, "health_endpoint": "/health"},
            "policy_engine": {"port": 8001, "health_endpoint": "/health"},
            "risk_evaluator": {"port": 8002, "health_endpoint": "/health"},
            "idp_connector": {"port": 8003, "health_endpoint": "/health"},
            "audit_logger": {"port": 8004, "health_endpoint": "/health"}
        }
        self.monitoring_data = []
        
    def print_header(self):
        """Imprime el encabezado del monitor"""
        print("=" * 80)
        print("🔍 MONITOR DEL SISTEMA ZTNA MODULAR")
        print("=" * 80)
        print(f"Fecha/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Directorio: {self.base_dir}")
        print("=" * 80)
        
    def check_module_health(self, module_name: str, port: int, endpoint: str) -> ModuleStatus:
        """Verifica la salud de un módulo específico"""
        start_time = time.time()
        
        try:
            url = f"http://localhost:{port}{endpoint}"
            response = requests.get(url, timeout=5)
            response_time = time.time() - start_time
            
            if response.status_code == 200:
                status = "healthy"
                try:
                    data = response.json()
                    uptime = data.get("uptime", "N/A")
                    version = data.get("version", "N/A")
                except:
                    uptime = "N/A"
                    version = "N/A"
            else:
                status = "warning"
                uptime = "N/A"
                version = "N/A"
                
        except requests.exceptions.RequestException:
            status = "error"
            response_time = 0.0
            uptime = "N/A"
            version = "N/A"
            
        return ModuleStatus(
            name=module_name,
            status=status,
            response_time=response_time,
            last_check=datetime.now(),
            uptime=uptime,
            version=version
        )
        
    def check_all_modules(self) -> List[ModuleStatus]:
        """Verifica la salud de todos los módulos"""
        print("🏥 Verificando estado de módulos...")
        
        module_statuses = []
        
        for module_name, config in self.modules.items():
            print(f"  🔍 Verificando {module_name}...", end=" ")
            
            status = self.check_module_health(
                module_name, 
                config["port"], 
                config["health_endpoint"]
            )
            
            module_statuses.append(status)
            
            # Imprimir estado con emoji
            if status.status == "healthy":
                print("✅")
            elif status.status == "warning":
                print("⚠️")
            else:
                print("❌")
                
        return module_statuses
        
    def get_system_metrics(self) -> SystemMetrics:
        """Obtiene métricas del sistema desde las bases de datos"""
        print("\n📊 Recolectando métricas del sistema...")
        
        metrics = SystemMetrics(
            total_requests=0,
            successful_requests=0,
            failed_requests=0,
            average_response_time=0.0,
            active_sessions=0,
            risk_evaluations=0,
            policy_decisions=0,
            audit_events=0
        )
        
        try:
            # Métricas del Policy Engine
            policy_db = self.base_dir / "data" / "policy_engine" / "policy_engine.db"
            if policy_db.exists():
                conn = sqlite3.connect(policy_db)
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) FROM access_decisions")
                metrics.policy_decisions = cursor.fetchone()[0] or 0
                
                cursor.execute("SELECT COUNT(*) FROM access_decisions WHERE decision = 'ALLOW'")
                metrics.successful_requests = cursor.fetchone()[0] or 0
                
                cursor.execute("SELECT COUNT(*) FROM access_decisions WHERE decision = 'DENY'")
                metrics.failed_requests = cursor.fetchone()[0] or 0
                
                conn.close()
                
            # Métricas del Risk Evaluator
            risk_db = self.base_dir / "data" / "risk_evaluator" / "risk_evaluator.db"
            if risk_db.exists():
                conn = sqlite3.connect(risk_db)
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) FROM risk_evaluations")
                metrics.risk_evaluations = cursor.fetchone()[0] or 0
                
                conn.close()
                
            # Métricas del IdP Connector
            idp_db = self.base_dir / "data" / "idp_connector" / "idp_connector.db"
            if idp_db.exists():
                conn = sqlite3.connect(idp_db)
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) FROM active_sessions WHERE expires_at > datetime('now')")
                metrics.active_sessions = cursor.fetchone()[0] or 0
                
                conn.close()
                
            # Métricas del Audit Logger
            audit_db = self.base_dir / "data" / "audit_logger" / "audit_logger.db"
            if audit_db.exists():
                conn = sqlite3.connect(audit_db)
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) FROM audit_events")
                metrics.audit_events = cursor.fetchone()[0] or 0
                
                conn.close()
                
            # Calcular totales
            metrics.total_requests = metrics.successful_requests + metrics.failed_requests
            
            if metrics.total_requests > 0:
                metrics.average_response_time = 0.1  # Simulado por ahora
                
        except Exception as e:
            print(f"⚠️ Error obteniendo métricas: {e}")
            
        return metrics
        
    def check_database_status(self) -> Dict[str, Dict]:
        """Verifica el estado de las bases de datos"""
        print("\n🗄️ Verificando estado de bases de datos...")
        
        db_status = {}
        
        for module_name in self.modules.keys():
            db_path = self.base_dir / "data" / module_name / f"{module_name}.db"
            
            if db_path.exists():
                try:
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    
                    # Verificar que la base de datos es accesible
                    cursor.execute("SELECT COUNT(*) FROM sqlite_master")
                    table_count = cursor.fetchone()[0]
                    
                    # Obtener tamaño del archivo
                    file_size = db_path.stat().st_size / 1024  # KB
                    
                    db_status[module_name] = {
                        "status": "accessible",
                        "table_count": table_count,
                        "file_size_kb": round(file_size, 2),
                        "last_modified": datetime.fromtimestamp(db_path.stat().st_mtime)
                    }
                    
                    conn.close()
                    print(f"  ✅ {module_name}: {table_count} tablas, {round(file_size, 2)} KB")
                    
                except Exception as e:
                    db_status[module_name] = {
                        "status": "error",
                        "error": str(e)
                    }
                    print(f"  ❌ {module_name}: Error - {e}")
            else:
                db_status[module_name] = {
                    "status": "not_found"
                }
                print(f"  ⚠️ {module_name}: Base de datos no encontrada")
                
        return db_status
        
    def check_log_files(self) -> Dict[str, Dict]:
        """Verifica el estado de los archivos de log"""
        print("\n📝 Verificando archivos de log...")
        
        log_status = {}
        logs_dir = self.base_dir / "logs"
        
        if not logs_dir.exists():
            print("  ⚠️ Directorio de logs no encontrado")
            return {}
            
        for module_name in self.modules.keys():
            module_log_dir = logs_dir / module_name
            
            if module_log_dir.exists():
                log_files = list(module_log_dir.glob("*.log"))
                
                if log_files:
                    # Obtener el archivo de log más reciente
                    latest_log = max(log_files, key=lambda x: x.stat().st_mtime)
                    file_size = latest_log.stat().st_size / 1024  # KB
                    last_modified = datetime.fromtimestamp(latest_log.stat().st_mtime)
                    
                    log_status[module_name] = {
                        "status": "active",
                        "log_files": len(log_files),
                        "latest_log": latest_log.name,
                        "file_size_kb": round(file_size, 2),
                        "last_modified": last_modified
                    }
                    
                    print(f"  ✅ {module_name}: {len(log_files)} archivos, último: {latest_log.name}")
                else:
                    log_status[module_name] = {
                        "status": "no_logs"
                    }
                    print(f"  ⚠️ {module_name}: Sin archivos de log")
            else:
                log_status[module_name] = {
                    "status": "no_directory"
                }
                print(f"  ⚠️ {module_name}: Directorio de logs no encontrado")
                
        return log_status
        
    def generate_alert_report(self, module_statuses: List[ModuleStatus]) -> List[str]:
        """Genera reporte de alertas basado en el estado de los módulos"""
        alerts = []
        
        for status in module_statuses:
            if status.status == "error":
                alerts.append(f"🚨 CRÍTICO: Módulo {status.name} no responde")
            elif status.status == "warning":
                alerts.append(f"⚠️ ADVERTENCIA: Módulo {status.name} con problemas")
            elif status.response_time > 1.0:  # Más de 1 segundo
                alerts.append(f"🐌 LENTO: Módulo {status.name} responde en {status.response_time:.2f}s")
                
        return alerts
        
    def print_status_summary(self, module_statuses: List[ModuleStatus], 
                           metrics: SystemMetrics, alerts: List[str]):
        """Imprime resumen del estado del sistema"""
        print("\n" + "=" * 80)
        print("📊 RESUMEN DEL ESTADO DEL SISTEMA")
        print("=" * 80)
        
        # Estado de módulos
        healthy_count = sum(1 for s in module_statuses if s.status == "healthy")
        warning_count = sum(1 for s in module_statuses if s.status == "warning")
        error_count = sum(1 for s in module_statuses if s.status == "error")
        
        print(f"🏥 MÓDULOS: {healthy_count} ✅ | {warning_count} ⚠️ | {error_count} ❌")
        
        # Métricas principales
        print(f"📈 REQUESTS: Total {metrics.total_requests} | Exitosos {metrics.successful_requests} | Fallidos {metrics.failed_requests}")
        print(f"🔐 SESIONES: {metrics.active_sessions} activas")
        print(f"⚖️ EVALUACIONES: {metrics.risk_evaluations} de riesgo | {metrics.policy_decisions} de políticas")
        print(f"📝 AUDITORÍA: {metrics.audit_events} eventos registrados")
        
        # Alertas
        if alerts:
            print(f"\n🚨 ALERTAS ({len(alerts)}):")
            for alert in alerts:
                print(f"   {alert}")
        else:
            print("\n✅ No hay alertas activas")
            
        print("=" * 80)
        
    def save_monitoring_data(self, module_statuses: List[ModuleStatus], 
                           metrics: SystemMetrics, db_status: Dict, log_status: Dict):
        """Guarda los datos de monitoreo para análisis histórico"""
        timestamp = datetime.now()
        
        monitoring_record = {
            "timestamp": timestamp.isoformat(),
            "module_statuses": [asdict(status) for status in module_statuses],
            "system_metrics": asdict(metrics),
            "database_status": db_status,
            "log_status": log_status
        }
        
        self.monitoring_data.append(monitoring_record)
        
        # Guardar en archivo JSON para análisis posterior
        monitoring_file = self.base_dir / "data" / "monitoring_history.json"
        try:
            with open(monitoring_file, 'w', encoding='utf-8') as f:
                json.dump(self.monitoring_data, f, indent=2, default=str)
        except Exception as e:
            print(f"⚠️ Error guardando datos de monitoreo: {e}")
            
    def run_continuous_monitoring(self, interval: int = 60):
        """Ejecuta monitoreo continuo"""
        print(f"\n🔄 Iniciando monitoreo continuo (intervalo: {interval}s)")
        print("Presiona Ctrl+C para detener")
        
        try:
            while True:
                print(f"\n{'='*40} {datetime.now().strftime('%H:%M:%S')} {'='*40}")
                
                # Ejecutar todas las verificaciones
                module_statuses = self.check_all_modules()
                metrics = self.get_system_metrics()
                db_status = self.check_database_status()
                log_status = self.check_log_files()
                
                # Generar alertas
                alerts = self.generate_alert_report(module_statuses)
                
                # Imprimir resumen
                self.print_status_summary(module_statuses, metrics, alerts)
                
                # Guardar datos
                self.save_monitoring_data(module_statuses, metrics, db_status, log_status)
                
                # Esperar hasta la siguiente verificación
                print(f"\n⏰ Próxima verificación en {interval} segundos...")
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n⏹️ Monitoreo detenido por el usuario")
            
    def run_single_check(self):
        """Ejecuta una sola verificación del sistema"""
        print("🔍 Ejecutando verificación única del sistema...")
        
        # Ejecutar todas las verificaciones
        module_statuses = self.check_all_modules()
        metrics = self.get_system_metrics()
        db_status = self.check_database_status()
        log_status = self.check_log_files()
        
        # Generar alertas
        alerts = self.generate_alert_report(module_statuses)
        
        # Imprimir resumen
        self.print_status_summary(module_statuses, metrics, alerts)
        
        # Guardar datos
        self.save_monitoring_data(module_statuses, metrics, db_status, log_status)
        
        return module_statuses, metrics, alerts

def main():
    """Función principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Monitor del Sistema ZTNA")
    parser.add_argument("--continuous", "-c", action="store_true", 
                       help="Ejecutar monitoreo continuo")
    parser.add_argument("--interval", "-i", type=int, default=60,
                       help="Intervalo de monitoreo en segundos (default: 60)")
    parser.add_argument("--single", "-s", action="store_true",
                       help="Ejecutar una sola verificación")
    
    args = parser.parse_args()
    
    monitor = ZTNASystemMonitor()
    monitor.print_header()
    
    try:
        if args.continuous:
            monitor.run_continuous_monitoring(args.interval)
        elif args.single:
            monitor.run_single_check()
        else:
            # Por defecto, ejecutar verificación única
            monitor.run_single_check()
            
    except KeyboardInterrupt:
        print("\n\n⏹️ Operación interrumpida por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Error en el monitor: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
