#!/usr/bin/env python3
"""
Test Completo del Sistema ZTNA
Prueba todos los componentes funcionando juntos
"""

import requests
import json
import time
from datetime import datetime

def test_complete_system():
    """Prueba el sistema completo"""
    print("=" * 70)
    print("TEST COMPLETO DEL SISTEMA ZTNA MODULAR")
    print("=" * 70)
    print()
    
    results = {
        'services': {},
        'integrations': {},
        'total_tests': 0,
        'passed': 0,
        'failed': 0
    }
    
    # 1. Verificar servicios
    print("1. VERIFICANDO SERVICIOS...")
    print("-" * 70)
    
    services = [
        ('Policy Engine', 'http://localhost:8001/health'),
        ('Risk Evaluator', 'http://localhost:8002/health'),
        ('IdP Connector', 'http://localhost:8003/health'),
        ('Audit Logger', 'http://localhost:8004/health'),
        ('AI Intelligence Hub', 'http://localhost:8005/health'),
        ('Device Registry', 'http://localhost:8006/health'),
        ('Dashboard', 'http://localhost:8007/health'),
        ('Edge Gateway', 'http://localhost:8080/health')
    ]
    
    for name, url in services:
        results['total_tests'] += 1
        try:
            response = requests.get(url, timeout=2)
            if response.status_code == 200:
                print(f"✅ {name}: OK")
                results['services'][name] = 'OK'
                results['passed'] += 1
            else:
                print(f"⚠ {name}: Status {response.status_code}")
                results['services'][name] = f'Status {response.status_code}'
                results['failed'] += 1
        except:
            print(f"❌ {name}: No responde")
            results['services'][name] = 'DOWN'
            results['failed'] += 1
    
    print()
    
    # 2. Test de integración: Autenticación → Evaluación de Riesgo → Acceso
    print("2. TEST DE INTEGRACIÓN COMPLETA...")
    print("-" * 70)
    
    try:
        # Paso 1: Autenticación
        print("   Paso 1: Autenticación...")
        auth_response = requests.post(
            'http://localhost:8003',
            json={
                'action': 'authenticate',
                'username': 'admin1',
                'password': 'admin123'
            },
            timeout=5
        )
        
        if auth_response.status_code == 200:
            auth_data = auth_response.json()
            session_id = auth_data.get('session_id')
            
            if session_id:
                print(f"      ✅ Autenticado (Session: {session_id[:8]}...)")
                
                # Paso 2: Evaluación de riesgo
                print("   Paso 2: Evaluación de riesgo...")
                risk_response = requests.post(
                    'http://localhost:8002',
                    json={
                        'action': 'evaluate',
                        'context': {
                            'user_id': auth_data.get('user_id'),
                            'client_ip': '192.168.1.100',
                            'resource': '/archivos-compartidos/administracion/politicas.txt',
                            'device_info': {
                                'edr_active': True,
                                'disk_encrypted': True
                            }
                        }
                    },
                    timeout=5
                )
                
                if risk_response.status_code == 200:
                    risk_data = risk_response.json()
                    risk_score = risk_data.get('risk_score', 0)
                    print(f"      ✅ Riesgo evaluado: {risk_score:.2f}")
                    
                    # Paso 3: Acceso a recurso
                    print("   Paso 3: Solicitud de acceso...")
                    access_response = requests.get(
                        'http://localhost:8080/archivos-compartidos/administracion/politicas.txt',
                        headers={'X-Session-ID': session_id},
                        timeout=5
                    )
                    
                    if access_response.status_code in [200, 403]:
                        print(f"      ✅ Acceso procesado (Status: {access_response.status_code})")
                        results['integrations']['full_flow'] = 'OK'
                        results['passed'] += 1
                    else:
                        print(f"      ⚠ Acceso con status inesperado: {access_response.status_code}")
                        results['integrations']['full_flow'] = f'Status {access_response.status_code}'
                else:
                    print(f"      ❌ Error en evaluación de riesgo: {risk_response.status_code}")
                    results['integrations']['full_flow'] = 'FAIL'
            else:
                print("      ❌ No se obtuvo session_id")
                results['integrations']['full_flow'] = 'FAIL'
        else:
            print(f"      ❌ Error de autenticación: {auth_response.status_code}")
            results['integrations']['full_flow'] = 'FAIL'
            
        results['total_tests'] += 1
        if results['integrations'].get('full_flow') == 'OK':
            results['passed'] += 1
        else:
            results['failed'] += 1
            
    except Exception as e:
        print(f"      ❌ Error en test de integración: {e}")
        results['integrations']['full_flow'] = f'ERROR: {str(e)[:50]}'
        results['total_tests'] += 1
        results['failed'] += 1
    
    print()
    
    # 3. Test de Dashboard
    print("3. VERIFICANDO DASHBOARD...")
    print("-" * 70)
    
    try:
        dashboard_response = requests.get('http://localhost:8007/', timeout=5)
        if dashboard_response.status_code == 200:
            print("✅ Dashboard accesible")
            results['integrations']['dashboard'] = 'OK'
            results['passed'] += 1
        else:
            print(f"⚠ Dashboard status: {dashboard_response.status_code}")
            results['integrations']['dashboard'] = f'Status {dashboard_response.status_code}'
            results['failed'] += 1
    except:
        print("❌ Dashboard no accesible")
        results['integrations']['dashboard'] = 'DOWN'
        results['failed'] += 1
    
    results['total_tests'] += 1
    print()
    
    # Resumen
    print("=" * 70)
    print("RESUMEN DEL TEST")
    print("=" * 70)
    print(f"Total de pruebas: {results['total_tests']}")
    print(f"✅ Pasadas: {results['passed']}")
    print(f"❌ Fallidas: {results['failed']}")
    print(f"Tasa de éxito: {(results['passed']/results['total_tests']*100) if results['total_tests'] > 0 else 0:.1f}%")
    print()
    
    # Servicios
    print("Estado de Servicios:")
    for name, status in results['services'].items():
        icon = "✅" if status == 'OK' else "❌"
        print(f"  {icon} {name}: {status}")
    
    print()
    
    # Integraciones
    if results['integrations']:
        print("Integraciones:")
        for name, status in results['integrations'].items():
            icon = "✅" if status == 'OK' else "❌"
            print(f"  {icon} {name}: {status}")
    
    print()
    print("=" * 70)
    
    if results['failed'] == 0:
        print("✅ SISTEMA COMPLETO FUNCIONANDO CORRECTAMENTE")
    else:
        print("⚠ ALGUNOS COMPONENTES REQUIEREN ATENCIÓN")
    
    # Guardar resultados
    with open('data/system_test_results.json', 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'results': results
        }, f, indent=2)
    
    print()
    print("📄 Resultados guardados en: data/system_test_results.json")
    
    return results

if __name__ == "__main__":
    test_complete_system()


