#!/usr/bin/env python3
"""
Prueba Demo de Microsegmentación de Red Lógica
Demuestra la segmentación por tipo de usuario y criticidad del sistema
"""

import requests
import json
import time
from datetime import datetime

def test_microsegmentation():
    """Prueba la microsegmentación del sistema"""
    print("=" * 70)
    print("PRUEBA DEMO: Microsegmentación de Red Lógica")
    print("=" * 70)
    print()
    
    base_url = "http://localhost:8080"
    
    # Definir segmentos de usuarios
    segments = {
        'contabilidad': {
            'user': 'contador1',
            'password': 'password123',
            'expected_resources': ['/archivos-compartidos/contabilidad/'],
            'denied_resources': ['/archivos-compartidos/recursos-humanos/']
        },
        'rrhh': {
            'user': 'rrhh1',
            'password': 'password123',
            'expected_resources': ['/archivos-compartidos/recursos-humanos/'],
            'denied_resources': ['/archivos-compartidos/contabilidad/']
        },
        'proyectos': {
            'user': 'proyecto1',
            'password': 'password123',
            'expected_resources': ['/archivos-compartidos/proyectos/'],
            'denied_resources': ['/archivos-compartidos/administracion/']
        },
        'administracion': {
            'user': 'admin1',
            'password': 'password123',
            'expected_resources': ['/archivos-compartidos/administracion/'],
            'denied_resources': []
        }
    }
    
    results = {
        'total_tests': 0,
        'passed': 0,
        'failed': 0,
        'details': []
    }
    
    print("🧪 Probando segmentación por grupos de usuarios...")
    print()
    
    for segment_name, segment_config in segments.items():
        print(f"📦 Segmento: {segment_name.upper()}")
        print(f"   Usuario: {segment_config['user']}")
        
        # Autenticar usuario
        try:
            auth_response = requests.post(
                "http://localhost:8003",
                json={
                    'action': 'authenticate',
                    'username': segment_config['user'],
                    'password': segment_config['password']
                },
                timeout=5
            )
            
            if auth_response.status_code != 200:
                print(f"   ❌ Error de autenticación")
                continue
            
            auth_data = auth_response.json()
            session_id = auth_data.get('session_id')
            
            if not session_id:
                print(f"   ❌ No se obtuvo session_id")
                continue
            
            print(f"   ✅ Autenticado (Session: {session_id[:8]}...)")
            
            # Probar acceso a recursos permitidos
            for resource in segment_config['expected_resources']:
                results['total_tests'] += 1
                print(f"   🔍 Probando acceso a: {resource}")
                
                try:
                    access_response = requests.get(
                        f"{base_url}{resource}",
                        headers={'X-Session-ID': session_id},
                        timeout=5
                    )
                    
                    if access_response.status_code == 200:
                        print(f"      ✅ Acceso PERMITIDO (esperado)")
                        results['passed'] += 1
                        results['details'].append({
                            'segment': segment_name,
                            'resource': resource,
                            'expected': 'ALLOW',
                            'actual': 'ALLOW',
                            'status': 'PASS'
                        })
                    else:
                        print(f"      ❌ Acceso DENEGADO (inesperado) - Status: {access_response.status_code}")
                        results['failed'] += 1
                        results['details'].append({
                            'segment': segment_name,
                            'resource': resource,
                            'expected': 'ALLOW',
                            'actual': 'DENY',
                            'status': 'FAIL'
                        })
                except Exception as e:
                    print(f"      ❌ Error: {e}")
                    results['failed'] += 1
            
            # Probar acceso a recursos denegados
            for resource in segment_config['denied_resources']:
                results['total_tests'] += 1
                print(f"   🔍 Probando acceso a: {resource} (debe ser DENEGADO)")
                
                try:
                    access_response = requests.get(
                        f"{base_url}{resource}",
                        headers={'X-Session-ID': session_id},
                        timeout=5
                    )
                    
                    if access_response.status_code == 403:
                        print(f"      ✅ Acceso DENEGADO (esperado)")
                        results['passed'] += 1
                        results['details'].append({
                            'segment': segment_name,
                            'resource': resource,
                            'expected': 'DENY',
                            'actual': 'DENY',
                            'status': 'PASS'
                        })
                    else:
                        print(f"      ❌ Acceso PERMITIDO (inesperado) - Status: {access_response.status_code}")
                        results['failed'] += 1
                        results['details'].append({
                            'segment': segment_name,
                            'resource': resource,
                            'expected': 'DENY',
                            'actual': 'ALLOW',
                            'status': 'FAIL'
                        })
                except Exception as e:
                    print(f"      ❌ Error: {e}")
                    results['failed'] += 1
            
            print()
            
        except Exception as e:
            print(f"   ❌ Error en segmento {segment_name}: {e}")
            print()
    
    # Resumen
    print("=" * 70)
    print("RESUMEN DE PRUEBAS")
    print("=" * 70)
    print(f"Total de pruebas: {results['total_tests']}")
    print(f"✅ Pasadas: {results['passed']}")
    print(f"❌ Fallidas: {results['failed']}")
    print(f"Tasa de éxito: {(results['passed']/results['total_tests']*100) if results['total_tests'] > 0 else 0:.1f}%")
    print()
    
    # Guardar resultados
    with open('data/microsegmentation_test_results.json', 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'results': results
        }, f, indent=2)
    
    print("📄 Resultados guardados en: data/microsegmentation_test_results.json")
    print()
    
    if results['failed'] == 0:
        print("✅ PRUEBA EXITOSA: La microsegmentación funciona correctamente")
    else:
        print("⚠️ PRUEBA PARCIAL: Algunas pruebas fallaron")
    
    return results


if __name__ == "__main__":
    test_microsegmentation()


