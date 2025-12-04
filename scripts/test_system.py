#!/usr/bin/env python3
"""
Script de Prueba del Sistema ZTNA
Verifica que todos los módulos funcionen correctamente
"""

import sys
import time
import requests
import subprocess
import threading
from pathlib import Path
import json

class SystemTester:
    """Tester del sistema ZTNA"""
    
    def __init__(self):
        self.base_dir = Path(".")
        self.services = [
            ("Edge Gateway", "edge_gateway/main.py", 8080),
            ("Policy Engine", "policy_engine/main.py", 8001),
            ("Risk Evaluator", "risk_evaluator/main.py", 8002),
            ("IdP Connector", "idp_connector/main.py", 8003),
            ("Audit Logger", "audit_logger/main.py", 8004)
        ]
        self.processes = []
        self.test_results = {}
    
    def start_services(self):
        """Inicia todos los servicios"""
        print("🚀 Iniciando servicios del sistema ZTNA...")
        
        for service_name, script_path, port in self.services:
            script_file = self.base_dir / script_path
            
            if script_file.exists():
                try:
                    # Iniciar servicio
                    process = subprocess.Popen([
                        sys.executable, str(script_file)
                    ], cwd=str(self.base_dir), 
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
                    
                    self.processes.append((service_name, process, port))
                    print(f"✓ {service_name} iniciado (PID: {process.pid})")
                    
                    # Esperar un poco entre servicios
                    time.sleep(3)
                    
                except Exception as e:
                    print(f"✗ Error iniciando {service_name}: {e}")
            else:
                print(f"✗ Script no encontrado: {script_path}")
        
        print(f"\nServicios iniciados: {len(self.processes)}")
        print("Esperando que los servicios estén listos...")
        time.sleep(5)  # Dar tiempo a que los servicios se inicialicen
    
    def test_health_endpoints(self):
        """Prueba los endpoints de salud de cada servicio"""
        print("\n🏥 Probando endpoints de salud...")
        
        for service_name, process, port in self.processes:
            try:
                response = requests.get(f"http://localhost:{port}/health", timeout=10)
                if response.status_code == 200:
                    health_data = response.json()
                    print(f"✓ {service_name}: {health_data.get('status', 'unknown')}")
                    self.test_results[service_name] = {
                        'health': 'OK',
                        'status': health_data.get('status', 'unknown')
                    }
                else:
                    print(f"✗ {service_name}: HTTP {response.status_code}")
                    self.test_results[service_name] = {
                        'health': 'ERROR',
                        'status': f"HTTP {response.status_code}"
                    }
            except requests.exceptions.RequestException as e:
                print(f"✗ {service_name}: {e}")
                self.test_results[service_name] = {
                    'health': 'ERROR',
                    'status': str(e)
                }
    
    def test_metrics_endpoints(self):
        """Prueba los endpoints de métricas de cada servicio"""
        print("\n📊 Probando endpoints de métricas...")
        
        for service_name, process, port in self.processes:
            try:
                response = requests.get(f"http://localhost:{port}/metrics", timeout=10)
                if response.status_code == 200:
                    print(f"✓ {service_name}: Métricas disponibles")
                    if 'metrics' not in self.test_results[service_name]:
                        self.test_results[service_name]['metrics'] = {}
                    self.test_results[service_name]['metrics'] = 'OK'
                else:
                    print(f"✗ {service_name}: Métricas HTTP {response.status_code}")
                    if 'metrics' not in self.test_results[service_name]:
                        self.test_results[service_name]['metrics'] = {}
                    self.test_results[service_name]['metrics'] = f"HTTP {response.status_code}"
            except requests.exceptions.RequestException as e:
                print(f"✗ {service_name}: Métricas {e}")
                if 'metrics' not in self.test_results[service_name]:
                    self.test_results[service_name]['metrics'] = {}
                self.test_results[service_name]['metrics'] = str(e)
    
    def test_edge_gateway_functionality(self):
        """Prueba funcionalidad específica del Edge Gateway"""
        print("\n🔐 Probando funcionalidad del Edge Gateway...")
        
        try:
            # Probar endpoint protegido sin autenticación
            response = requests.get("http://localhost:8080/protected", timeout=10)
            if response.status_code == 401:
                print("✓ Edge Gateway: Autenticación requerida (correcto)")
                self.test_results['Edge Gateway']['auth'] = 'OK'
            else:
                print(f"⚠ Edge Gateway: Respuesta inesperada HTTP {response.status_code}")
                self.test_results['Edge Gateway']['auth'] = f"HTTP {response.status_code}"
            
            # Probar endpoint de salud
            response = requests.get("http://localhost:8080/health", timeout=10)
            if response.status_code == 200:
                print("✓ Edge Gateway: Health check funcionando")
                self.test_results['Edge Gateway']['health_check'] = 'OK'
            else:
                print(f"✗ Edge Gateway: Health check falló")
                self.test_results['Edge Gateway']['health_check'] = 'ERROR'
                
        except Exception as e:
            print(f"✗ Edge Gateway: Error en pruebas - {e}")
            self.test_results['Edge Gateway']['auth'] = 'ERROR'
            self.test_results['Edge Gateway']['health_check'] = 'ERROR'
    
    def test_idp_connector_functionality(self):
        """Prueba funcionalidad específica del IdP Connector"""
        print("\n👤 Probando funcionalidad del IdP Connector...")
        
        try:
            # Probar autenticación con usuario válido
            auth_data = {
                "action": "authenticate",
                "username": "admin",
                "password": "admin123"
            }
            
            response = requests.post("http://localhost:8003/", json=auth_data, timeout=10)
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    print("✓ IdP Connector: Autenticación exitosa")
                    self.test_results['IdP Connector']['auth'] = 'OK'
                else:
                    print(f"⚠ IdP Connector: Autenticación falló - {result.get('reason', 'unknown')}")
                    self.test_results['IdP Connector']['auth'] = 'FAILED'
            else:
                print(f"✗ IdP Connector: HTTP {response.status_code}")
                self.test_results['IdP Connector']['auth'] = f"HTTP {response.status_code}"
                
        except Exception as e:
            print(f"✗ IdP Connector: Error en pruebas - {e}")
            self.test_results['IdP Connector']['auth'] = 'ERROR'
    
    def test_policy_engine_functionality(self):
        """Prueba funcionalidad específica del Policy Engine"""
        print("\n📜 Probando funcionalidad del Policy Engine...")
        
        try:
            # Probar evaluación de políticas
            policy_data = {
                "user_id": "admin-001",
                "resource": "/admin/panel",
                "action": "GET",
                "client_ip": "192.168.1.100",
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
            }
            
            response = requests.post("http://localhost:8001/", json=policy_data, timeout=10)
            if response.status_code == 200:
                result = response.json()
                print(f"✓ Policy Engine: Evaluación completada - {result.get('allowed', 'unknown')}")
                self.test_results['Policy Engine']['evaluation'] = 'OK'
            else:
                print(f"✗ Policy Engine: HTTP {response.status_code}")
                self.test_results['Policy Engine']['evaluation'] = f"HTTP {response.status_code}"
                
        except Exception as e:
            print(f"✗ Policy Engine: Error en pruebas - {e}")
            self.test_results['Policy Engine']['evaluation'] = 'ERROR'
    
    def test_risk_evaluator_functionality(self):
        """Prueba funcionalidad específica del Risk Evaluator"""
        print("\n⚠️ Probando funcionalidad del Risk Evaluator...")
        
        try:
            # Probar evaluación de riesgo
            risk_data = {
                "user_id": "admin-001",
                "client_ip": "192.168.1.100",
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "resource": "/admin/panel",
                "action": "GET"
            }
            
            response = requests.post("http://localhost:8002/", json=risk_data, timeout=10)
            if response.status_code == 200:
                result = response.json()
                risk_score = result.get('risk_score', 0)
                print(f"✓ Risk Evaluator: Riesgo evaluado - Score: {risk_score}")
                self.test_results['Risk Evaluator']['evaluation'] = 'OK'
            else:
                print(f"✗ Risk Evaluator: HTTP {response.status_code}")
                self.test_results['Risk Evaluator']['evaluation'] = f"HTTP {response.status_code}"
                
        except Exception as e:
            print(f"✗ Risk Evaluator: Error en pruebas - {e}")
            self.test_results['Risk Evaluator']['evaluation'] = 'ERROR'
    
    def test_audit_logger_functionality(self):
        """Prueba funcionalidad específica del Audit Logger"""
        print("\n📝 Probando funcionalidad del Audit Logger...")
        
        try:
            # Probar logging de evento
            audit_data = {
                "event_type": "ACCESS_ATTEMPT",
                "severity": "INFO",
                "user_id": "admin-001",
                "client_ip": "192.168.1.100",
                "resource": "/admin/panel",
                "action": "GET",
                "result": "ALLOWED"
            }
            
            response = requests.post("http://localhost:8004/", json=audit_data, timeout=10)
            if response.status_code == 200:
                result = response.json()
                print(f"✓ Audit Logger: Evento registrado - ID: {result.get('event_id', 'unknown')}")
                self.test_results['Audit Logger']['logging'] = 'OK'
            else:
                print(f"✗ Audit Logger: HTTP {response.status_code}")
                self.test_results['Audit Logger']['logging'] = f"HTTP {response.status_code}"
                
        except Exception as e:
            print(f"✗ Audit Logger: Error en pruebas - {e}")
            self.test_results['Audit Logger']['logging'] = 'ERROR'
    
    def run_all_tests(self):
        """Ejecuta todas las pruebas"""
        print("🧪 INICIANDO PRUEBAS DEL SISTEMA ZTNA")
        print("=" * 50)
        
        try:
            # Iniciar servicios
            self.start_services()
            
            # Pruebas básicas
            self.test_health_endpoints()
            self.test_metrics_endpoints()
            
            # Pruebas específicas
            self.test_edge_gateway_functionality()
            self.test_idp_connector_functionality()
            self.test_policy_engine_functionality()
            self.test_risk_evaluator_functionality()
            self.test_audit_logger_functionality()
            
            # Mostrar resultados
            self.show_test_results()
            
        except KeyboardInterrupt:
            print("\n⚠️ Pruebas interrumpidas por el usuario")
        except Exception as e:
            print(f"\n💥 Error durante las pruebas: {e}")
        finally:
            # Detener servicios
            self.stop_services()
    
    def show_test_results(self):
        """Muestra los resultados de las pruebas"""
        print("\n📊 RESULTADOS DE LAS PRUEBAS")
        print("=" * 50)
        
        total_services = len(self.test_results)
        healthy_services = 0
        
        for service_name, results in self.test_results.items():
            print(f"\n{service_name}:")
            
            # Contar servicios saludables
            service_healthy = True
            
            for test_name, result in results.items():
                status_icon = "✓" if result == "OK" else "✗"
                print(f"  {test_name}: {status_icon} {result}")
                
                if result != "OK":
                    service_healthy = False
            
            if service_healthy:
                healthy_services += 1
        
        print(f"\n{'='*50}")
        print(f"RESUMEN: {healthy_services}/{total_services} servicios funcionando correctamente")
        
        if healthy_services == total_services:
            print("🎉 ¡TODOS LOS SERVICIOS FUNCIONAN CORRECTAMENTE!")
        elif healthy_services > total_services / 2:
            print("⚠️ La mayoría de servicios funcionan, revisar los que fallan")
        else:
            print("💥 Muchos servicios tienen problemas, revisar configuración")
    
    def stop_services(self):
        """Detiene todos los servicios"""
        print("\n🛑 Deteniendo servicios...")
        
        for service_name, process, port in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"✓ {service_name} detenido")
            except subprocess.TimeoutExpired:
                process.kill()
                print(f"⚠ {service_name} forzado a detener")
            except Exception as e:
                print(f"✗ Error deteniendo {service_name}: {e}")

def main():
    """Función principal"""
    print("🧪 TESTER DEL SISTEMA ZTNA")
    print("Este script probará que todos los módulos funcionen correctamente")
    print("Presiona Ctrl+C para detener las pruebas\n")
    
    tester = SystemTester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()
