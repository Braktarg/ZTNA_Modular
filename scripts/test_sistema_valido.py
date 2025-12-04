#!/usr/bin/env python3
"""
Script de Prueba del Sistema ZTNA con Entradas Válidas
Prueba funcionalidad normal del sistema con usuarios legítimos
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path

class Colors:
    """Colores para output"""
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'

class ZTNAValidTester:
    """Tester para operaciones válidas del sistema ZTNA"""
    
    def __init__(self):
        self.idp_url = "http://localhost:8003"
        self.edge_gateway_url = "http://localhost:8080"
        self.risk_evaluator_url = "http://localhost:8002"
        self.policy_engine_url = "http://localhost:8001"
        self.audit_logger_url = "http://localhost:8004"
        self.dashboard_url = "http://localhost:8007"
        
        self.results = {
            'total_tests': 0,
            'passed': 0,
            'failed': 0,
            'details': []
        }
        
        # Usuarios válidos del sistema
        self.valid_users = [
            {'username': 'admin', 'password': 'admin123', 'role': 'admin'},
            {'username': 'contador1', 'password': 'cont123', 'role': 'contador'},
            {'username': 'rrhh1', 'password': 'rrhh123', 'role': 'rrhh'}
        ]
    
    def log(self, message: str, level: str = "INFO"):
        """Log con colores"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        color_map = {
            "INFO": Colors.CYAN,
            "SUCCESS": Colors.GREEN,
            "WARNING": Colors.YELLOW,
            "ERROR": Colors.RED,
            "TEST": Colors.BLUE
        }
        color = color_map.get(level, Colors.CYAN)
        print(f"{color}[{timestamp}] {message}{Colors.END}")
    
    def test_result(self, test_name: str, passed: bool, details: str = ""):
        """Registra resultado de test"""
        self.results['total_tests'] += 1
        if passed:
            self.results['passed'] += 1
            self.log(f"✅ {test_name}: PASADO", "SUCCESS")
        else:
            self.results['failed'] += 1
            self.log(f"❌ {test_name}: FALLIDO - {details}", "ERROR")
        
        self.results['details'].append({
            'test': test_name,
            'passed': passed,
            'details': details,
            'timestamp': datetime.now().isoformat()
        })
    
    def test_service_health(self):
        """Prueba salud de servicios"""
        self.log("🏥 Probando salud de servicios...", "TEST")
        
        services = [
            ("IdP Connector", self.idp_url),
            ("Edge Gateway", self.edge_gateway_url),
            ("Risk Evaluator", self.risk_evaluator_url),
            ("Policy Engine", self.policy_engine_url),
            ("Audit Logger", self.audit_logger_url),
            ("Dashboard", self.dashboard_url)
        ]
        
        all_healthy = True
        for name, url in services:
            try:
                response = requests.get(f"{url}/health", timeout=2)
                if response.status_code == 200:
                    self.log(f"   ✅ {name}: UP", "SUCCESS")
                else:
                    self.log(f"   ❌ {name}: DOWN (Status {response.status_code})", "ERROR")
                    all_healthy = False
            except Exception as e:
                self.log(f"   ❌ {name}: ERROR - {str(e)}", "ERROR")
                all_healthy = False
        
        self.test_result("Service Health Check", all_healthy, 
                        "Todos los servicios UP" if all_healthy else "Algunos servicios DOWN")
    
    def test_valid_authentication(self):
        """Prueba autenticación válida"""
        self.log("🔐 Probando autenticación válida...", "TEST")
        
        all_passed = True
        tokens = {}
        
        for user in self.valid_users:
            try:
                response = requests.post(
                    f"{self.idp_url}/",
                    json={
                        'action': 'authenticate',
                        'username': user['username'],
                        'password': user['password']
                    },
                    timeout=2
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success', False):
                        token = data.get('jwt_token', '')
                        session_id = data.get('session_id', '')
                        tokens[user['username']] = {
                            'token': token,
                            'session_id': session_id
                        }
                        self.log(f"   ✅ Usuario {user['username']}: Autenticado exitosamente", "SUCCESS")
                    else:
                        self.log(f"   ❌ Usuario {user['username']}: Autenticación fallida - {data.get('reason', '')}", "ERROR")
                        all_passed = False
                else:
                    self.log(f"   ❌ Usuario {user['username']}: Status {response.status_code}", "ERROR")
                    all_passed = False
            except Exception as e:
                self.log(f"   ❌ Usuario {user['username']}: ERROR - {str(e)}", "ERROR")
                all_passed = False
        
        self.test_result("Valid Authentication", all_passed,
                        f"{len(tokens)}/{len(self.valid_users)} usuarios autenticados")
        return tokens
    
    def test_session_validation(self, tokens: Dict[str, Dict]):
        """Prueba validación de sesiones"""
        self.log("🎫 Probando validación de sesiones...", "TEST")
        
        all_passed = True
        
        for username, token_data in tokens.items():
            try:
                response = requests.post(
                    f"{self.idp_url}/",
                    json={
                        'action': 'validate_session',
                        'session_id': token_data['session_id']
                    },
                    timeout=2
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('valid', False):
                        self.log(f"   ✅ Sesión de {username}: Válida", "SUCCESS")
                    else:
                        self.log(f"   ❌ Sesión de {username}: Inválida", "ERROR")
                        all_passed = False
                else:
                    self.log(f"   ❌ Sesión de {username}: Status {response.status_code}", "ERROR")
                    all_passed = False
            except Exception as e:
                self.log(f"   ❌ Sesión de {username}: ERROR - {str(e)}", "ERROR")
                all_passed = False
        
        self.test_result("Session Validation", all_passed,
                        f"{len(tokens)} sesiones validadas")
    
    def test_protected_resource_access(self, tokens: Dict[str, Dict]):
        """Prueba acceso a recursos protegidos"""
        self.log("🔒 Probando acceso a recursos protegidos...", "TEST")
        
        all_passed = True
        
        for username, token_data in tokens.items():
            try:
                response = requests.get(
                    f"{self.edge_gateway_url}/api/protected",
                    headers={
                        'Authorization': f"Bearer {token_data['token']}"
                    },
                    timeout=2
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('status') == 'access_granted':
                        self.log(f"   ✅ {username}: Acceso concedido (Risk: {data.get('risk_score', 'N/A')})", "SUCCESS")
                    else:
                        self.log(f"   ⚠️  {username}: Acceso con estado {data.get('status', 'unknown')}", "WARNING")
                elif response.status_code == 401:
                    self.log(f"   ❌ {username}: No autorizado (token inválido)", "ERROR")
                    all_passed = False
                elif response.status_code == 403:
                    self.log(f"   ❌ {username}: Acceso denegado", "ERROR")
                    all_passed = False
                else:
                    self.log(f"   ❌ {username}: Status {response.status_code}", "ERROR")
                    all_passed = False
            except Exception as e:
                self.log(f"   ❌ {username}: ERROR - {str(e)}", "ERROR")
                all_passed = False
        
        self.test_result("Protected Resource Access", all_passed,
                        f"Acceso a recursos protegidos para {len(tokens)} usuarios")
    
    def test_risk_evaluation(self):
        """Prueba evaluación de riesgo con contexto válido"""
        self.log("📊 Probando evaluación de riesgo...", "TEST")
        
        try:
            context = {
                'user_id': 'admin',
                'resource': '/api/data',
                'ip_address': '192.168.1.100',
                'device_id': 'device-001',
                'location': 'Santiago, Chile',
                'time_of_day': '09:00'
            }
            
            response = requests.post(
                f"{self.risk_evaluator_url}/evaluate",
                json=context,
                timeout=2
            )
            
            if response.status_code == 200:
                data = response.json()
                risk_level = data.get('risk_level', 'UNKNOWN')
                risk_score = data.get('risk_score', 0)
                self.log(f"   ✅ Evaluación de riesgo: {risk_level} (Score: {risk_score})", "SUCCESS")
                self.test_result("Risk Evaluation", True, f"Risk Level: {risk_level}, Score: {risk_score}")
            else:
                self.test_result("Risk Evaluation", False, f"Status {response.status_code}")
        except Exception as e:
            self.test_result("Risk Evaluation", False, str(e))
    
    def test_policy_evaluation(self):
        """Prueba evaluación de políticas"""
        self.log("📋 Probando evaluación de políticas...", "TEST")
        
        try:
            request = {
                'user_id': 'admin',
                'resource': '/api/data',
                'action': 'read',
                'context': {
                    'ip_address': '192.168.1.100',
                    'time': datetime.now().isoformat()
                }
            }
            
            response = requests.post(
                f"{self.policy_engine_url}/evaluate",
                json=request,
                timeout=2
            )
            
            if response.status_code == 200:
                data = response.json()
                allowed = data.get('allowed', False)
                self.log(f"   ✅ Política evaluada: {'PERMITIDO' if allowed else 'DENEGADO'}", "SUCCESS")
                self.test_result("Policy Evaluation", True, f"Result: {'ALLOWED' if allowed else 'DENIED'}")
            else:
                self.test_result("Policy Evaluation", False, f"Status {response.status_code}")
        except Exception as e:
            self.test_result("Policy Evaluation", False, str(e))
    
    def test_audit_logging(self):
        """Prueba logging de auditoría"""
        self.log("📝 Probando logging de auditoría...", "TEST")
        
        try:
            # Buscar eventos recientes
            response = requests.get(
                f"{self.audit_logger_url}/search?limit=10",
                timeout=2
            )
            
            if response.status_code == 200:
                data = response.json()
                events = data.get('events', [])
                self.log(f"   ✅ Eventos encontrados: {len(events)}", "SUCCESS")
                self.test_result("Audit Logging", True, f"{len(events)} eventos recuperados")
            else:
                self.test_result("Audit Logging", False, f"Status {response.status_code}")
        except Exception as e:
            self.test_result("Audit Logging", False, str(e))
    
    def test_dashboard_access(self):
        """Prueba acceso al dashboard"""
        self.log("📊 Probando acceso al dashboard...", "TEST")
        
        try:
            response = requests.get(
                f"{self.dashboard_url}/",
                timeout=2
            )
            
            if response.status_code == 200:
                content = response.text
                if 'ZTNA' in content or 'Dashboard' in content:
                    self.log(f"   ✅ Dashboard accesible", "SUCCESS")
                    self.test_result("Dashboard Access", True, "Dashboard cargado correctamente")
                else:
                    self.test_result("Dashboard Access", False, "Contenido inesperado")
            else:
                self.test_result("Dashboard Access", False, f"Status {response.status_code}")
        except Exception as e:
            self.test_result("Dashboard Access", False, str(e))
    
    def test_concurrent_sessions(self):
        """Prueba creación de múltiples sesiones válidas"""
        self.log("🔄 Probando sesiones concurrentes válidas...", "TEST")
        
        user = self.valid_users[0]  # admin
        sessions_created = 0
        max_sessions = 3
        
        for i in range(max_sessions):
            try:
                response = requests.post(
                    f"{self.idp_url}/",
                    json={
                        'action': 'authenticate',
                        'username': user['username'],
                        'password': user['password']
                    },
                    timeout=2
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success', False):
                        sessions_created += 1
                        self.log(f"   ✅ Sesión {i+1}/{max_sessions} creada", "SUCCESS")
                    else:
                        reason = data.get('reason', '')
                        if 'Límite de sesiones' in reason:
                            self.log(f"   ⚠️  Sesión {i+1}: Límite alcanzado (esperado)", "WARNING")
                        else:
                            self.log(f"   ❌ Sesión {i+1}: {reason}", "ERROR")
            except Exception as e:
                self.log(f"   ❌ Sesión {i+1}: ERROR - {str(e)}", "ERROR")
        
        # Debería permitir hasta 3 sesiones
        passed = sessions_created >= 1 and sessions_created <= max_sessions
        self.test_result("Concurrent Sessions", passed,
                        f"{sessions_created} sesiones creadas (máximo: {max_sessions})")
    
    def test_logout(self, tokens: Dict[str, Dict]):
        """Prueba cierre de sesión"""
        self.log("🚪 Probando cierre de sesión...", "TEST")
        
        all_passed = True
        
        for username, token_data in list(tokens.items())[:1]:  # Solo probar con un usuario
            try:
                response = requests.post(
                    f"{self.idp_url}/",
                    json={
                        'action': 'terminate_session',
                        'session_id': token_data['session_id']
                    },
                    timeout=2
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success', False):
                        self.log(f"   ✅ Sesión de {username}: Cerrada exitosamente", "SUCCESS")
                    else:
                        self.log(f"   ❌ Sesión de {username}: Error al cerrar", "ERROR")
                        all_passed = False
                else:
                    self.log(f"   ❌ Sesión de {username}: Status {response.status_code}", "ERROR")
                    all_passed = False
            except Exception as e:
                self.log(f"   ❌ Sesión de {username}: ERROR - {str(e)}", "ERROR")
                all_passed = False
        
        self.test_result("Logout", all_passed, "Cierre de sesión funcional")
    
    def run_all_tests(self):
        """Ejecuta todos los tests"""
        print(f"{Colors.BOLD}{Colors.CYAN}")
        print("=" * 70)
        print("  PRUEBA DEL SISTEMA ZTNA CON ENTRADAS VÁLIDAS")
        print("=" * 70)
        print(f"{Colors.END}")
        print()
        
        # Test 1: Salud de servicios
        self.test_service_health()
        print()
        
        # Test 2: Autenticación válida
        tokens = self.test_valid_authentication()
        print()
        
        if not tokens:
            self.log("⚠️  No se pudieron obtener tokens. Algunos tests se omitirán.", "WARNING")
            print()
        else:
            # Test 3: Validación de sesiones
            self.test_session_validation(tokens)
            print()
            
            # Test 4: Acceso a recursos protegidos
            self.test_protected_resource_access(tokens)
            print()
            
            # Test 5: Cierre de sesión
            self.test_logout(tokens)
            print()
        
        # Test 6: Evaluación de riesgo
        self.test_risk_evaluation()
        print()
        
        # Test 7: Evaluación de políticas
        self.test_policy_evaluation()
        print()
        
        # Test 8: Audit logging
        self.test_audit_logging()
        print()
        
        # Test 9: Dashboard
        self.test_dashboard_access()
        print()
        
        # Test 10: Sesiones concurrentes
        self.test_concurrent_sessions()
        print()
        
        # Generar reporte
        self.generate_report()
    
    def generate_report(self):
        """Genera reporte final"""
        print(f"{Colors.BOLD}{Colors.CYAN}")
        print("=" * 70)
        print("  REPORTE FINAL DE PRUEBAS VÁLIDAS")
        print("=" * 70)
        print(f"{Colors.END}")
        print()
        
        total = self.results['total_tests']
        passed = self.results['passed']
        failed = self.results['failed']
        success_rate = (passed / total * 100) if total > 0 else 0
        
        print(f"Total de tests ejecutados: {total}")
        print(f"{Colors.GREEN}✅ Tests pasados: {passed}{Colors.END}")
        print(f"{Colors.RED}❌ Tests fallidos: {failed}{Colors.END}")
        print(f"Tasa de éxito: {success_rate:.1f}%")
        print()
        
        # Guardar reporte
        report_file = Path("data/valid_tests_report.json")
        report_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print(f"📄 Reporte guardado en: {report_file}")
        print()
        
        # Resumen final
        if failed == 0:
            print(f"{Colors.GREEN}{Colors.BOLD}✅ SISTEMA FUNCIONAL: Todas las pruebas pasaron exitosamente{Colors.END}")
        elif success_rate >= 80:
            print(f"{Colors.YELLOW}⚠️  SISTEMA MAYORMENTE FUNCIONAL: {success_rate:.1f}% de pruebas pasaron{Colors.END}")
        else:
            print(f"{Colors.RED}🔴 SISTEMA CON PROBLEMAS: Solo {success_rate:.1f}% de pruebas pasaron{Colors.END}")
        
        print("=" * 70)

def main():
    """Función principal"""
    tester = ZTNAValidTester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()


