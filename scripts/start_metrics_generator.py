#!/usr/bin/env python3
"""
Generador de métricas en tiempo real para Grafana
Ejecuta este script y déjalo corriendo para generar datos continuos
"""

import requests
import time
import random
import sys

def generate_metrics_loop():
    """Genera métricas continuamente"""
    print("🚀 Generador de Métricas para Grafana")
    print("=" * 50)
    print("Generando actividad continua...")
    print("Presiona Ctrl+C para detener")
    print()
    
    users = ['admin', 'contador1', 'rrhh1']
    resources = [
        '/archivos-compartidos/publico/info.txt',
        '/archivos-compartidos/contabilidad/balances/',
        '/archivos-compartidos/administracion/politicas.txt'
    ]
    
    sessions = []
    iteration = 0
    
    try:
        while True:
            iteration += 1
            
            # Autenticaciones (cada 5 iteraciones)
            if iteration % 5 == 0:
                try:
                    user = random.choice(users)
                    password = 'admin123' if user == 'admin' else ('cont123' if user == 'contador1' else 'rrhh123')
                    r = requests.post('http://localhost:8003', 
                                    json={'action': 'authenticate', 'username': user, 'password': password},
                                    timeout=2)
                    if r.status_code == 200 and r.json().get('success'):
                        sessions.append({'user': user, 'jwt': r.json().get('jwt_token', '')})
                        print(f"[{iteration}] ✅ Auth: {user}")
                except:
                    pass
            
            # Evaluaciones de riesgo (cada 2 iteraciones)
            if iteration % 2 == 0 and sessions:
                try:
                    session = random.choice(sessions)
                    resource = random.choice(resources)
                    client_ip = f"192.168.1.{random.randint(100, 200)}"
                    r = requests.post('http://localhost:8002',
                                    json={'action': 'evaluate', 'context': {
                                        'user_id': session['user'],
                                        'client_ip': client_ip,
                                        'resource': resource,
                                        'device_info': {'edr_active': True, 'disk_encrypted': True}
                                    }}, timeout=2)
                    if r.status_code == 200:
                        risk = r.json().get('risk_level', 'UNKNOWN')
                        print(f"[{iteration}] ✅ Risk: {risk}")
                except:
                    pass
            
            # Requests (cada 3 iteraciones)
            if iteration % 3 == 0 and sessions:
                try:
                    session = random.choice(sessions)
                    r = requests.get('http://localhost:8080/health',
                                    headers={'Authorization': f"Bearer {session['jwt']}"},
                                    timeout=2)
                    if r.status_code in [200, 403]:
                        print(f"[{iteration}] ✅ Request: {r.status_code}")
                except:
                    pass
            
            time.sleep(3)  # Esperar 3 segundos entre iteraciones
            
    except KeyboardInterrupt:
        print("\n⏹ Detenido")

if __name__ == "__main__":
    generate_metrics_loop()


