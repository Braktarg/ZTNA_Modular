#!/usr/bin/env python3
"""
Script para generar datos de prueba para el Dashboard
Simula accesos, evaluaciones de riesgo y alertas
"""

import requests
import json
import time
import random
from datetime import datetime, timezone, timedelta

def generate_test_data():
    """Genera datos de prueba para el dashboard"""
    print("=" * 70)
    print("  GENERANDO DATOS DE PRUEBA PARA EL DASHBOARD")
    print("=" * 70)
    print()
    
    # Autenticar usuarios
    users = [
        {'username': 'admin', 'password': 'admin123'},
        {'username': 'contador1', 'password': 'cont123'},
        {'username': 'rrhh1', 'password': 'rrhh123'}
    ]
    
    sessions = []
    
    print("1. Autenticando usuarios...")
    for user in users:
        try:
            response = requests.post(
                'http://localhost:8003',
                json={
                    'action': 'authenticate',
                    'username': user['username'],
                    'password': user['password']
                },
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    sessions.append({
                        'username': user['username'],
                        'session_id': data.get('session_id'),
                        'jwt_token': data.get('jwt_token')
                    })
                    print(f"   ✅ {user['username']} autenticado")
        except Exception as e:
            print(f"   ⚠ Error autenticando {user['username']}: {e}")
    
    print()
    
    # Generar evaluaciones de riesgo
    print("2. Generando evaluaciones de riesgo...")
    risk_levels = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
    resources = [
        '/archivos-compartidos/publico/info.txt',
        '/archivos-compartidos/contabilidad/balances/',
        '/archivos-compartidos/administracion/politicas.txt',
        '/archivos-compartidos/rrhh/nominas/'
    ]
    
    for i in range(20):
        try:
            user = random.choice(sessions) if sessions else None
            if not user:
                break
                
            risk_level = random.choice(risk_levels)
            resource = random.choice(resources)
            
            # Generar IP (algunas internas, algunas externas)
            if random.random() < 0.7:
                client_ip = f"192.168.1.{random.randint(100, 200)}"
            else:
                client_ip = f"203.0.113.{random.randint(1, 255)}"
            
            response = requests.post(
                'http://localhost:8002',
                json={
                    'action': 'evaluate',
                    'context': {
                        'user_id': user['username'],
                        'client_ip': client_ip,
                        'resource': resource,
                        'device_info': {
                            'edr_active': random.choice([True, False]),
                            'disk_encrypted': random.choice([True, False]),
                            'antivirus_updated': random.choice([True, False]),
                            'patch_level_days': random.randint(0, 90)
                        }
                    }
                },
                timeout=5
            )
            
            if response.status_code == 200:
                print(f"   ✅ Evaluación {i+1}/20 generada")
            time.sleep(0.2)  # Pequeña pausa entre requests
        except Exception as e:
            print(f"   ⚠ Error generando evaluación {i+1}: {e}")
    
    print()
    
    # Generar accesos a través del Edge Gateway
    print("3. Generando accesos a través del Edge Gateway...")
    for i in range(10):
        try:
            user = random.choice(sessions) if sessions else None
            if not user:
                break
                
            response = requests.get(
                'http://localhost:8080/health',
                headers={'Authorization': f"Bearer {user['jwt_token']}"},
                timeout=5
            )
            
            if response.status_code in [200, 403]:
                print(f"   ✅ Acceso {i+1}/10 generado")
            time.sleep(0.3)
        except Exception as e:
            print(f"   ⚠ Error generando acceso {i+1}: {e}")
    
    print()
    
    # Registrar dispositivos
    print("4. Registrando dispositivos...")
    for i in range(5):
        try:
            response = requests.post(
                'http://localhost:8006',
                json={
                    'action': 'register',
                    'device_data': {
                        'device_name': f'Dispositivo Test {i+1}',
                        'device_type': random.choice(['LAPTOP', 'DESKTOP', 'MOBILE']),
                        'mac_address': f'00:11:22:33:44:{i+1:02d}',
                        'ip_address': f'192.168.1.{100+i}',
                        'os_type': random.choice(['Windows', 'Linux', 'macOS']),
                        'os_version': '11',
                        'edr_active': random.choice([True, False]),
                        'disk_encrypted': random.choice([True, False]),
                        'antivirus_updated': random.choice([True, False]),
                        'patch_level_days': random.randint(0, 30)
                    }
                },
                timeout=5
            )
            
            if response.status_code == 200:
                print(f"   ✅ Dispositivo {i+1}/5 registrado")
            time.sleep(0.2)
        except Exception as e:
            print(f"   ⚠ Error registrando dispositivo {i+1}: {e}")
    
    print()
    print("=" * 70)
    print("✅ DATOS DE PRUEBA GENERADOS")
    print("=" * 70)
    print()
    print("El dashboard debería mostrar datos en los próximos 10 segundos.")
    print("Refresca la página para ver los datos actualizados.")
    print()

if __name__ == "__main__":
    generate_test_data()


