#!/usr/bin/env python3
"""
Script para generar actividad continua y métricas para Grafana
Ejecuta este script y déjalo corriendo para generar datos en tiempo real
"""

import requests
import time
import random
from datetime import datetime

def generate_continuous_metrics(duration_minutes=5):
    """Genera actividad continua durante X minutos"""
    print("=" * 70)
    print("  GENERADOR DE MÉTRICAS CONTINUAS PARA GRAFANA")
    print("=" * 70)
    print(f"Generando actividad durante {duration_minutes} minutos...")
    print("Presiona Ctrl+C para detener")
    print()
    
    users = ['admin', 'contador1', 'rrhh1']
    resources = [
        '/archivos-compartidos/publico/info.txt',
        '/archivos-compartidos/contabilidad/balances/',
        '/archivos-compartidos/administracion/politicas.txt',
        '/archivos-compartidos/rrhh/nominas/'
    ]
    
    sessions = []
    start_time = time.time()
    end_time = start_time + (duration_minutes * 60)
    iteration = 0
    
    try:
        while time.time() < end_time:
            iteration += 1
            
            # Autenticaciones
            if random.random() < 0.3:  # 30% probabilidad
                try:
                    user = random.choice(users)
                    response = requests.post(
                        'http://localhost:8003',
                        json={
                            'action': 'authenticate',
                            'username': user,
                            'password': 'admin123' if user == 'admin' else ('cont123' if user == 'contador1' else 'rrhh123')
                        },
                        timeout=2
                    )
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('success'):
                            sessions.append({
                                'user': user,
                                'jwt': data.get('jwt_token', '')
                            })
                            print(f"[{iteration}] ✅ Autenticación: {user}")
                except:
                    pass
            
            # Evaluaciones de riesgo
            if random.random() < 0.5:  # 50% probabilidad
                try:
                    if sessions:
                        session = random.choice(sessions)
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
                                    'user_id': session['user'],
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
                            timeout=2
                        )
                        if response.status_code == 200:
                            data = response.json()
                            risk_level = data.get('risk_level', 'UNKNOWN')
                            print(f"[{iteration}] ✅ Evaluación: {risk_level} - {session['user']}")
                except:
                    pass
            
            # Requests al Edge Gateway
            if random.random() < 0.4 and sessions:  # 40% probabilidad
                try:
                    session = random.choice(sessions)
                    response = requests.get(
                        'http://localhost:8080/health',
                        headers={'Authorization': f"Bearer {session['jwt']}"},
                        timeout=2
                    )
                    if response.status_code in [200, 403]:
                        print(f"[{iteration}] ✅ Request: {response.status_code}")
                except:
                    pass
            
            # Esperar antes de la siguiente iteración
            time.sleep(2)  # Generar actividad cada 2 segundos
            
            # Mostrar progreso cada 10 iteraciones
            if iteration % 10 == 0:
                elapsed = time.time() - start_time
                remaining = end_time - time.time()
                print(f"   Progreso: {elapsed/60:.1f}min / {duration_minutes}min | Restante: {remaining/60:.1f}min")
        
        print()
        print("=" * 70)
        print("✅ Generación de métricas completada")
        print("=" * 70)
        
    except KeyboardInterrupt:
        print()
        print("=" * 70)
        print("⏹ Generación detenida por el usuario")
        print("=" * 70)

if __name__ == "__main__":
    import sys
    duration = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    generate_continuous_metrics(duration)


