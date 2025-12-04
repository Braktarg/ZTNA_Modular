#!/usr/bin/env python3
"""
Script de Prueba Completa del Sistema ZTNA
Prueba el flujo completo: autenticación, evaluación de políticas, evaluación de riesgo y auditoría
"""

import requests
import json
import time
from pathlib import Path

class ZTNASystemTester:
    """Tester del sistema ZTNA completo"""
    
    def __init__(self):
        self.base_urls = {
            'edge_gateway': 'http://localhost:8080',
            'policy_engine': 'http://localhost:8001',
            'risk_evaluator': 'http://localhost:8002',
            'idp_connector': 'http://localhost:8003',
            'audit_logger': 'http://localhost:8004'
        }
        self.test_results = {}
        
    def test_health_checks(self):
        """Prueba los health checks de todos los servicios"""
        print("🏥 Probando health checks...")
        
        for service_name, url in self.base_urls.items():
            try:
                response = requests.get(f"{url}/health", timeout=5)
                if response.status_code == 200:
                    health_data = response.json()
                    print(f"  ✅ {service_name}: {health_data.get('status', 'unknown')}")
                    self.test_results[service_name] = {'health': 'OK'}
                else:
                    print(f"  ❌ {service_name}: HTTP {response.status_code}")
                    self.test_results[service_name] = {'health': 'ERROR'}
            except Exception as e:
                print(f"  ❌ {service_name}: {e}")
                self.test_results[service_name] = {'health': 'ERROR'}
    
    def test_authentication(self):
        """Prueba la autenticación de usuarios"""
        print("\n🔐 Probando autenticación...")
        
        test_users = [
            ('admin', 'admin123', 'Administrador'),
            ('contador1', 'contador123', 'Contador 1'),
            ('rrhh1', 'rrhh789', 'RRHH 1')
        ]
        
        for username, password, description in test_users:
            try:
                response = requests.post(
                    f"{self.base_urls['idp_connector']}/",
                    json={
                        'action': 'authenticate',
                        'username': username,
                        'password': password
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    auth_data = response.json()
                    if auth_data.get('success'):
                        print(f"  ✅ {description} ({username}): Autenticación exitosa")
                        self.test_results[f'auth_{username}'] = 'OK'
                    else:
                        print(f"  ❌ {description} ({username}): {auth_data.get('reason', 'Error desconocido')}")
                        self.test_results[f'auth_{username}'] = 'ERROR'
                else:
                    print(f"  ❌ {description} ({username}): HTTP {response.status_code}")
                    self.test_results[f'auth_{username}'] = 'ERROR'
                    
            except Exception as e:
                print(f"  ❌ {description} ({username}): {e}")
                self.test_results[f'auth_{username}'] = 'ERROR'
    
    def test_policy_evaluation(self):
        """Prueba la evaluación de políticas"""
        print("\n📜 Probando evaluación de políticas...")
        
        test_resources = [
            ('/archivos-compartidos/contabilidad/facturas/factura-001.txt', 'Factura de contabilidad'),
            ('/archivos-compartidos/recursos-humanos/nominas/nomina-enero-2025.txt', 'Nómina de RRHH'),
            ('/archivos-compartidos/proyectos/proyecto-a/plan-proyecto.txt', 'Plan de proyecto'),
            ('/archivos-compartidos/administracion/politicas/politica-seguridad.txt', 'Política de seguridad')
        ]
        
        for resource, description in test_resources:
            try:
                response = requests.post(
                    f"{self.base_urls['policy_engine']}/",
                    json={
                        'user_id': 'admin-001',
                        'resource': resource,
                        'action': 'READ',
                        'client_ip': '127.0.0.1'
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    policy_data = response.json()
                    decision = policy_data.get('allowed', False)
                    reason = policy_data.get('reason', 'Sin razón')
                    print(f"  {'✅' if decision else '❌'} {description}: {reason}")
                    self.test_results[f'policy_{resource.replace("/", "_")}'] = 'ALLOWED' if decision else 'DENIED'
                else:
                    print(f"  ❌ {description}: HTTP {response.status_code}")
                    self.test_results[f'policy_{resource.replace("/", "_")}'] = 'ERROR'
                    
            except Exception as e:
                print(f"  ❌ {description}: {e}")
                self.test_results[f'policy_{resource.replace("/", "_")}'] = 'ERROR'
    
    def test_risk_evaluation(self):
        """Prueba la evaluación de riesgo"""
        print("\n⚠️ Probando evaluación de riesgo...")
        
        test_contexts = [
            ('127.0.0.1', 'Localhost - Bajo riesgo'),
            ('192.168.1.100', 'Red interna - Riesgo medio'),
            ('8.8.8.8', 'Internet público - Alto riesgo')
        ]
        
        for client_ip, description in test_contexts:
            try:
                response = requests.post(
                    f"{self.base_urls['risk_evaluator']}/",
                    json={
                        'user_id': 'admin-001',
                        'client_ip': client_ip,
                        'resource': '/archivos-compartidos/contabilidad/',
                        'action': 'READ'
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    risk_data = response.json()
                    risk_score = risk_data.get('risk_score', 0)
                    risk_level = risk_data.get('risk_level', 'UNKNOWN')
                    print(f"  📊 {description}: Score {risk_score:.1f} - Nivel {risk_level}")
                    self.test_results[f'risk_{client_ip.replace(".", "_")}'] = f'Score: {risk_score}'
                else:
                    print(f"  ❌ {description}: HTTP {response.status_code}")
                    self.test_results[f'risk_{client_ip.replace(".", "_")}'] = 'ERROR'
                    
            except Exception as e:
                print(f"  ❌ {description}: {e}")
                self.test_results[f'risk_{client_ip.replace(".", "_")}'] = 'ERROR'
    
    def test_audit_logging(self):
        """Prueba el sistema de auditoría"""
        print("\n📝 Probando sistema de auditoría...")
        
        test_events = [
            ('ACCESS_ATTEMPT', 'INFO', 'Intento de acceso a archivo'),
            ('POLICY_EVALUATION', 'INFO', 'Evaluación de política'),
            ('RISK_EVALUATION', 'WARNING', 'Evaluación de riesgo alta')
        ]
        
        for event_type, severity, description in test_events:
            try:
                response = requests.post(
                    f"{self.base_urls['audit_logger']}/",
                    json={
                        'event_type': event_type,
                        'severity': severity,
                        'user_id': 'admin-001',
                        'client_ip': '127.0.0.1',
                        'resource': '/archivos-compartidos/test/',
                        'action': 'READ',
                        'result': 'TEST'
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    audit_data = response.json()
                    if audit_data.get('success'):
                        event_id = audit_data.get('event_id', 'N/A')
                        print(f"  ✅ {description}: Evento registrado - ID: {event_id}")
                        self.test_results[f'audit_{event_type.lower()}'] = 'OK'
                    else:
                        print(f"  ❌ {description}: Error registrando evento")
                        self.test_results[f'audit_{event_type.lower()}'] = 'ERROR'
                else:
                    print(f"  ❌ {description}: HTTP {response.status_code}")
                    self.test_results[f'audit_{event_type.lower()}'] = 'ERROR'
                    
            except Exception as e:
                print(f"  ❌ {description}: {e}")
                self.test_results[f'audit_{event_type.lower()}'] = 'ERROR'
    
    def test_file_access_simulation(self):
        """Simula el acceso a archivos compartidos"""
        print("\n📁 Simulando acceso a archivos compartidos...")
        
        test_files = [
            'archivos-compartidos/contabilidad/facturas/factura-001.txt',
            'archivos-compartidos/recursos-humanos/nominas/nomina-enero-2025.txt',
            'archivos-compartidos/proyectos/proyecto-a/plan-proyecto.txt',
            'archivos-compartidos/administracion/politicas/politica-seguridad.txt'
        ]
        
        for file_path in test_files:
            try:
                # Verificar que el archivo existe
                if Path(file_path).exists():
                    print(f"  ✅ {file_path}: Archivo disponible")
                    self.test_results[f'file_{file_path.replace("/", "_")}'] = 'EXISTS'
                else:
                    print(f"  ❌ {file_path}: Archivo no encontrado")
                    self.test_results[f'file_{file_path.replace("/", "_")}'] = 'NOT_FOUND'
                    
            except Exception as e:
                print(f"  ❌ {file_path}: {e}")
                self.test_results[f'file_{file_path.replace("/", "_")}'] = 'ERROR'
    
    def show_results_summary(self):
        """Muestra un resumen de los resultados de las pruebas"""
        print("\n" + "="*60)
        print("📊 RESUMEN DE PRUEBAS DEL SISTEMA ZTNA")
        print("="*60)
        
        # Contar resultados
        total_tests = len(self.test_results)
        successful_tests = sum(1 for result in self.test_results.values() if 'OK' in str(result) or 'EXISTS' in str(result))
        failed_tests = total_tests - successful_tests
        
        print(f"Total de pruebas: {total_tests}")
        print(f"Pruebas exitosas: {successful_tests}")
        print(f"Pruebas fallidas: {failed_tests}")
        print(f"Tasa de éxito: {(successful_tests/total_tests)*100:.1f}%")
        
        print("\nDetalles por categoría:")
        
        # Agrupar por categoría
        categories = {}
        for test_name, result in self.test_results.items():
            category = test_name.split('_')[0]
            if category not in categories:
                categories[category] = []
            categories[category].append((test_name, result))
        
        for category, tests in categories.items():
            print(f"\n{category.upper()}:")
            for test_name, result in tests:
                status = "✅" if 'OK' in str(result) or 'EXISTS' in str(result) else "❌"
                print(f"  {status} {test_name}: {result}")
        
        if failed_tests == 0:
            print("\n🎉 ¡TODAS LAS PRUEBAS EXITOSAS! El sistema ZTNA está funcionando correctamente.")
        else:
            print(f"\n⚠️ {failed_tests} pruebas fallaron. Revisar configuración del sistema.")
    
    def run_all_tests(self):
        """Ejecuta todas las pruebas"""
        print("🧪 INICIANDO PRUEBAS COMPLETAS DEL SISTEMA ZTNA")
        print("="*60)
        
        try:
            # Ejecutar todas las pruebas
            self.test_health_checks()
            self.test_authentication()
            self.test_policy_evaluation()
            self.test_risk_evaluation()
            self.test_audit_logging()
            self.test_file_access_simulation()
            
            # Mostrar resumen
            self.show_results_summary()
            
        except KeyboardInterrupt:
            print("\n⚠️ Pruebas interrumpidas por el usuario")
        except Exception as e:
            print(f"\n💥 Error durante las pruebas: {e}")

def main():
    """Función principal"""
    tester = ZTNASystemTester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()
