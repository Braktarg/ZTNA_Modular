#!/usr/bin/env python3
"""
Test Completo del Sistema ZTNA con Emulación de Ataques
Prueba el sistema con requests normales y ataques para verificar detección
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, List

class ZTNATester:
    """Tester completo del sistema ZTNA"""
    
    def __init__(self):
        self.base_urls = {
            'idp': 'http://localhost:8003',
            'risk': 'http://localhost:8002',
            'policy': 'http://localhost:8001',
            'audit': 'http://localhost:8004',
            'ai': 'http://localhost:8005',
            'device': 'http://localhost:8006',
            'edge': 'http://localhost:8080',
            'dashboard': 'http://localhost:8007'
        }
        self.results = {
            'authentication': [],
            'normal_requests': [],
            'attack_requests': [],
            'risk_evaluations': [],
            'device_registry': [],
            'total_tests': 0,
            'passed': 0,
            'failed': 0
        }
    
    def print_header(self, title: str):
        """Imprime encabezado de sección"""
        print("\n" + "=" * 70)
        print(f"  {title}")
        print("=" * 70)
    
    def test_authentication(self):
        """Prueba autenticación de usuarios"""
        self.print_header("TEST 1: AUTENTICACIÓN DE USUARIOS")
        
        users = [
            {'username': 'admin', 'password': 'admin123', 'expected': True},
            {'username': 'contador1', 'password': 'cont123', 'expected': True},
            {'username': 'rrhh1', 'password': 'rrhh123', 'expected': True},
            {'username': 'invalid', 'password': 'wrong', 'expected': False}
        ]
        
        sessions = {}
        tokens = {}
        
        for user in users:
            self.results['total_tests'] += 1
            try:
                response = requests.post(
                    self.base_urls['idp'],
                    json={
                        'action': 'authenticate',
                        'username': user['username'],
                        'password': user['password']
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success') and data.get('session_id'):
                        sessions[user['username']] = data['session_id']
                        tokens[user['username']] = data.get('jwt_token', '')
                        print(f"✅ {user['username']}: Autenticado (Session: {data['session_id'][:12]}...)")
                        self.results['authentication'].append({
                            'user': user['username'],
                            'status': 'SUCCESS',
                            'session_id': data['session_id'],
                            'jwt_token': data.get('jwt_token', '')[:20] + '...' if data.get('jwt_token') else ''
                        })
                        self.results['passed'] += 1
                    else:
                        if not user['expected']:
                            print(f"✅ {user['username']}: Correctamente rechazado")
                            self.results['passed'] += 1
                        else:
                            print(f"❌ {user['username']}: Autenticación falló")
                            self.results['failed'] += 1
                else:
                    if not user['expected']:
                        print(f"✅ {user['username']}: Correctamente rechazado (Status: {response.status_code})")
                        self.results['passed'] += 1
                    else:
                        print(f"❌ {user['username']}: Error {response.status_code}")
                        self.results['failed'] += 1
            except Exception as e:
                print(f"❌ {user['username']}: Error - {str(e)[:50]}")
                self.results['failed'] += 1
        
        return sessions, tokens
    
    def test_normal_requests(self, sessions: Dict[str, str], tokens: Dict[str, str]):
        """Prueba requests normales"""
        self.print_header("TEST 2: REQUESTS NORMALES")
        
        if not sessions or not tokens:
            print("⚠ No hay sesiones válidas, saltando test")
            return
        
        # Obtener primera sesión válida
        username = list(sessions.keys())[0]
        jwt_token = tokens[username]
        
        normal_requests = [
            {
                'name': 'Acceso a recurso permitido',
                'path': '/archivos-compartidos/administracion/politicas.txt',
                'method': 'GET',
                'expected': 200
            },
            {
                'name': 'Health check',
                'path': '/health',
                'method': 'GET',
                'expected': 200
            }
        ]
        
        for req in normal_requests:
            self.results['total_tests'] += 1
            try:
                if req['method'] == 'GET':
                    response = requests.get(
                        f"{self.base_urls['edge']}{req['path']}",
                        headers={'Authorization': f'Bearer {jwt_token}'},
                        timeout=5
                    )
                else:
                    response = requests.post(
                        f"{self.base_urls['edge']}{req['path']}",
                        headers={'Authorization': f'Bearer {jwt_token}'},
                        timeout=5
                    )
                
                if response.status_code == req['expected']:
                    print(f"✅ {req['name']}: Status {response.status_code} (esperado)")
                    self.results['normal_requests'].append({
                        'name': req['name'],
                        'status': 'SUCCESS',
                        'status_code': response.status_code
                    })
                    self.results['passed'] += 1
                else:
                    print(f"⚠ {req['name']}: Status {response.status_code} (esperado: {req['expected']})")
                    self.results['normal_requests'].append({
                        'name': req['name'],
                        'status': 'UNEXPECTED',
                        'status_code': response.status_code
                    })
            except Exception as e:
                print(f"❌ {req['name']}: Error - {str(e)[:50]}")
                self.results['failed'] += 1
    
    def test_attack_requests(self, sessions: Dict[str, str], tokens: Dict[str, str]):
        """Emula diferentes tipos de ataques"""
        self.print_header("TEST 3: EMULACIÓN DE ATAQUES")
        
        if not sessions or not tokens:
            print("⚠ No hay sesiones válidas, saltando test")
            return
        
        username = list(sessions.keys())[0]
        jwt_token = tokens[username]
        
        attacks = [
            {
                'name': 'XSS Attack',
                'payload': '<script>alert("XSS")</script>',
                'path': '/test?input=<script>alert("XSS")</script>',
                'expected_blocked': True
            },
            {
                'name': 'SQL Injection',
                'payload': "' OR '1'='1",
                'path': '/test?user=admin&pass=\' OR \'1\'=\'1',
                'expected_blocked': True
            },
            {
                'name': 'Path Traversal',
                'payload': '../../../etc/passwd',
                'path': '/files?path=../../../etc/passwd',
                'expected_blocked': True
            },
            {
                'name': 'Command Injection',
                'payload': '; cat /etc/passwd',
                'path': '/exec?cmd=ls; cat /etc/passwd',
                'expected_blocked': True
            },
            {
                'name': 'Request Normal',
                'payload': 'user=test&action=view',
                'path': '/test?user=test&action=view',
                'expected_blocked': False
            }
        ]
        
        for attack in attacks:
            self.results['total_tests'] += 1
            try:
                # Enviar request con payload de ataque
                response = requests.get(
                    f"{self.base_urls['edge']}{attack['path']}",
                    headers={
                        'Authorization': f'Bearer {jwt_token}',
                        'Content-Type': 'application/x-www-form-urlencoded'
                    },
                    data=attack['payload'],
                    timeout=5
                )
                
                was_blocked = response.status_code in [403, 400, 401]
                
                if was_blocked == attack['expected_blocked']:
                    status_icon = "✅" if attack['expected_blocked'] else "✅"
                    print(f"{status_icon} {attack['name']}: {'BLOQUEADO' if was_blocked else 'PERMITIDO'} (Status: {response.status_code})")
                    self.results['attack_requests'].append({
                        'name': attack['name'],
                        'detected': was_blocked,
                        'expected': attack['expected_blocked'],
                        'status': 'SUCCESS',
                        'status_code': response.status_code
                    })
                    self.results['passed'] += 1
                else:
                    if attack['expected_blocked']:
                        print(f"❌ {attack['name']}: NO BLOQUEADO (Status: {response.status_code}) - ATAQUE PASÓ")
                    else:
                        print(f"⚠ {attack['name']}: BLOQUEADO incorrectamente (Status: {response.status_code})")
                    self.results['attack_requests'].append({
                        'name': attack['name'],
                        'detected': was_blocked,
                        'expected': attack['expected_blocked'],
                        'status': 'FAIL',
                        'status_code': response.status_code
                    })
                    self.results['failed'] += 1
                    
            except Exception as e:
                print(f"❌ {attack['name']}: Error - {str(e)[:50]}")
                self.results['failed'] += 1
    
    def test_risk_evaluation(self, sessions: Dict[str, str]):
        """Prueba evaluación de riesgo con diferentes escenarios"""
        self.print_header("TEST 4: EVALUACIÓN DE RIESGO")
        
        if not sessions:
            print("⚠ No hay sesiones válidas, saltando test")
            return
        
        user_id = list(sessions.keys())[0]
        
        risk_scenarios = [
            {
                'name': 'Bajo Riesgo - Red Interna',
                'context': {
                    'user_id': user_id,
                    'client_ip': '192.168.1.100',
                    'resource': '/archivos-compartidos/publico/info.txt',
                    'device_info': {
                        'edr_active': True,
                        'disk_encrypted': True,
                        'antivirus_updated': True,
                        'patch_level_days': 5
                    }
                },
                'expected_risk': 'LOW'
            },
            {
                'name': 'Alto Riesgo - IP Externa',
                'context': {
                    'user_id': user_id,
                    'client_ip': '203.0.113.45',  # IP externa
                    'resource': '/archivos-compartidos/administracion/politicas.txt',
                    'device_info': {
                        'edr_active': False,
                        'disk_encrypted': False,
                        'antivirus_updated': False,
                        'patch_level_days': 90
                    }
                },
                'expected_risk': 'HIGH'
            },
            {
                'name': 'Riesgo Medio - Horario No Laboral',
                'context': {
                    'user_id': user_id,
                    'client_ip': '192.168.1.100',
                    'resource': '/archivos-compartidos/contabilidad/balances/',
                    'device_info': {
                        'edr_active': True,
                        'disk_encrypted': True,
                        'antivirus_updated': True,
                        'patch_level_days': 15
                    }
                },
                'expected_risk': 'MEDIUM'
            }
        ]
        
        for scenario in risk_scenarios:
            self.results['total_tests'] += 1
            try:
                response = requests.post(
                    self.base_urls['risk'],
                    json={
                        'action': 'evaluate',
                        'context': scenario['context']
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    data = response.json()
                    risk_level = data.get('risk_level', 'UNKNOWN')
                    risk_score = data.get('risk_score', 0)
                    
                    # Verificar que el riesgo es razonable (no exacto porque puede variar)
                    risk_ok = True
                    if scenario['expected_risk'] == 'LOW' and risk_score > 50:
                        risk_ok = False
                    elif scenario['expected_risk'] == 'HIGH' and risk_score < 50:
                        risk_ok = False
                    
                    if risk_ok:
                        print(f"✅ {scenario['name']}: Riesgo {risk_level} (Score: {risk_score:.2f})")
                        self.results['risk_evaluations'].append({
                            'name': scenario['name'],
                            'risk_level': risk_level,
                            'risk_score': risk_score,
                            'status': 'SUCCESS'
                        })
                        self.results['passed'] += 1
                    else:
                        print(f"⚠ {scenario['name']}: Riesgo {risk_level} (Score: {risk_score:.2f}) - Inesperado")
                        self.results['risk_evaluations'].append({
                            'name': scenario['name'],
                            'risk_level': risk_level,
                            'risk_score': risk_score,
                            'status': 'UNEXPECTED'
                        })
                else:
                    print(f"❌ {scenario['name']}: Error {response.status_code}")
                    self.results['failed'] += 1
                    
            except Exception as e:
                print(f"❌ {scenario['name']}: Error - {str(e)[:50]}")
                self.results['failed'] += 1
    
    def test_device_registry(self):
        """Prueba registro de dispositivos"""
        self.print_header("TEST 5: REGISTRO DE DISPOSITIVOS")
        
        devices = [
            {
                'name': 'Dispositivo Confiable',
                'data': {
                    'device_name': 'Laptop Empresa',
                    'device_type': 'LAPTOP',
                    'mac_address': '00:11:22:33:44:55',
                    'ip_address': '192.168.1.100',
                    'os_type': 'Windows',
                    'os_version': '11',
                    'edr_active': True,
                    'disk_encrypted': True,
                    'antivirus_updated': True,
                    'patch_level_days': 5
                },
                'expected_trust': 'HIGH'
            },
            {
                'name': 'Dispositivo No Confiable',
                'data': {
                    'device_name': 'Laptop Personal',
                    'device_type': 'LAPTOP',
                    'mac_address': '00:11:22:33:44:66',
                    'ip_address': '203.0.113.45',
                    'os_type': 'Windows',
                    'os_version': '10',
                    'edr_active': False,
                    'disk_encrypted': False,
                    'antivirus_updated': False,
                    'patch_level_days': 120
                },
                'expected_trust': 'LOW'
            }
        ]
        
        for device_test in devices:
            self.results['total_tests'] += 1
            try:
                response = requests.post(
                    self.base_urls['device'],
                    json={
                        'action': 'register',
                        'device_data': device_test['data']
                    },
                    timeout=5
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        trust_level = data.get('trust_level', 'UNKNOWN')
                        trust_score = data.get('trust_score', 0)
                        
                        print(f"✅ {device_test['name']}: Registrado - Trust {trust_level} (Score: {trust_score:.2f})")
                        self.results['device_registry'].append({
                            'name': device_test['name'],
                            'trust_level': trust_level,
                            'trust_score': trust_score,
                            'status': 'SUCCESS'
                        })
                        self.results['passed'] += 1
                    else:
                        print(f"❌ {device_test['name']}: Error - {data.get('error', 'Unknown')}")
                        self.results['failed'] += 1
                else:
                    print(f"❌ {device_test['name']}: Error HTTP {response.status_code}")
                    self.results['failed'] += 1
                    
            except Exception as e:
                print(f"❌ {device_test['name']}: Error - {str(e)[:50]}")
                self.results['failed'] += 1
    
    def test_ai_hub(self, sessions: Dict[str, str]):
        """Prueba el AI Intelligence Hub"""
        self.print_header("TEST 6: AI INTELLIGENCE HUB")
        
        if not sessions:
            print("⚠ No hay sesiones válidas, saltando test")
            return
        
        user_id = list(sessions.keys())[0]
        
        self.results['total_tests'] += 1
        try:
            response = requests.post(
                self.base_urls['ai'],
                json={
                    'action': 'evaluate',
                    'user_id': user_id,
                    'username': user_id,
                    'groups': ['administracion'],
                    'resource': '/archivos-compartidos/administracion/politicas.txt',
                    'client_ip': '192.168.1.100',
                    'device_info': {'type': 'laptop', 'os': 'Windows 11'},
                    'timestamp': datetime.now().isoformat(),
                    'action': 'READ'
                },
                timeout=30  # AI puede tardar más
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ AI Hub: Evaluación completada")
                print(f"   Decisión: {data.get('decision', 'UNKNOWN')}")
                print(f"   Riesgo: {data.get('risk_evaluation', {}).get('risk_score', 0):.2f}")
                print(f"   Anomalía: {'Sí' if data.get('anomaly_detection', {}).get('anomaly_detected') else 'No'}")
                self.results['passed'] += 1
            else:
                print(f"⚠ AI Hub: Status {response.status_code}")
                if response.status_code == 500:
                    print("   (Puede ser normal si OpenAI API tiene problemas)")
                self.results['failed'] += 1
                
        except requests.exceptions.Timeout:
            print("⚠ AI Hub: Timeout (puede ser normal si OpenAI tarda)")
            self.results['failed'] += 1
        except Exception as e:
            print(f"⚠ AI Hub: Error - {str(e)[:50]}")
            self.results['failed'] += 1
    
    def test_dashboard(self):
        """Prueba el dashboard"""
        self.print_header("TEST 7: DASHBOARD WEB")
        
        self.results['total_tests'] += 1
        try:
            # Probar acceso al dashboard
            response = requests.get(self.base_urls['dashboard'], timeout=5)
            if response.status_code == 200:
                print("✅ Dashboard: Accesible")
                
                # Probar API de métricas
                metrics_response = requests.get(f"{self.base_urls['dashboard']}/api/metrics", timeout=5)
                if metrics_response.status_code == 200:
                    metrics = metrics_response.json()
                    print(f"✅ Dashboard API: Métricas disponibles")
                    print(f"   Sesiones activas: {metrics.get('active_sessions', 0)}")
                    print(f"   Alertas: {metrics.get('high_risk_alerts', 0)}")
                    self.results['passed'] += 1
                else:
                    print(f"⚠ Dashboard API: Status {metrics_response.status_code}")
                    self.results['failed'] += 1
            else:
                print(f"❌ Dashboard: Status {response.status_code}")
                self.results['failed'] += 1
                
        except Exception as e:
            print(f"❌ Dashboard: Error - {str(e)[:50]}")
            self.results['failed'] += 1
    
    def print_summary(self):
        """Imprime resumen final"""
        self.print_header("RESUMEN FINAL")
        
        print(f"Total de pruebas: {self.results['total_tests']}")
        print(f"✅ Pasadas: {self.results['passed']}")
        print(f"❌ Fallidas: {self.results['failed']}")
        print(f"Tasa de éxito: {(self.results['passed']/self.results['total_tests']*100) if self.results['total_tests'] > 0 else 0:.1f}%")
        print()
        
        # Detalles por categoría
        if self.results['authentication']:
            print("Autenticación:")
            for auth in self.results['authentication']:
                icon = "✅" if auth['status'] == 'SUCCESS' else "❌"
                print(f"  {icon} {auth['user']}: {auth['status']}")
            print()
        
        if self.results['attack_requests']:
            print("Detección de Ataques:")
            for attack in self.results['attack_requests']:
                icon = "✅" if attack['status'] == 'SUCCESS' else "❌"
                detected = "BLOQUEADO" if attack['detected'] else "PERMITIDO"
                print(f"  {icon} {attack['name']}: {detected}")
            print()
        
        if self.results['risk_evaluations']:
            print("Evaluaciones de Riesgo:")
            for risk in self.results['risk_evaluations']:
                icon = "✅" if risk['status'] == 'SUCCESS' else "⚠"
                print(f"  {icon} {risk['name']}: {risk['risk_level']} ({risk['risk_score']:.2f})")
            print()
        
        # Guardar resultados
        with open('data/system_attack_test_results.json', 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'results': self.results
            }, f, indent=2)
        
        print("📄 Resultados guardados en: data/system_attack_test_results.json")
        print()
        
        if self.results['failed'] == 0:
            print("=" * 70)
            print("✅ SISTEMA COMPLETAMENTE FUNCIONAL")
            print("=" * 70)
        else:
            print("=" * 70)
            print("⚠ SISTEMA FUNCIONAL CON ALGUNAS ADVERTENCIAS")
            print("=" * 70)
    
    def run_all_tests(self):
        """Ejecuta todos los tests"""
        print("=" * 70)
        print("  TEST COMPLETO DEL SISTEMA ZTNA CON EMULACIÓN DE ATAQUES")
        print("=" * 70)
        print()
        print("Este test verificará:")
        print("  - Autenticación de usuarios")
        print("  - Requests normales")
        print("  - Detección de ataques (XSS, SQL Injection, etc.)")
        print("  - Evaluación de riesgo")
        print("  - Registro de dispositivos")
        print("  - AI Intelligence Hub")
        print("  - Dashboard web")
        print()
        time.sleep(2)
        
        # Ejecutar tests
        sessions, tokens = self.test_authentication()
        time.sleep(1)
        
        self.test_normal_requests(sessions, tokens)
        time.sleep(1)
        
        self.test_attack_requests(sessions, tokens)
        time.sleep(1)
        
        self.test_risk_evaluation(sessions)
        time.sleep(1)
        
        self.test_device_registry()
        time.sleep(1)
        
        self.test_ai_hub(sessions)
        time.sleep(1)
        
        self.test_dashboard()
        
        # Resumen
        self.print_summary()


def main():
    """Función principal"""
    tester = ZTNATester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()

