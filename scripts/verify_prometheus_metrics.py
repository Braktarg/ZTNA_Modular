#!/usr/bin/env python3
"""
Script para verificar que Prometheus esté scrapeando métricas correctamente
"""

import requests
import json
import time

def check_prometheus_targets():
    """Verifica el estado de los targets en Prometheus"""
    print("=" * 70)
    print("  VERIFICACIÓN DE PROMETHEUS")
    print("=" * 70)
    print()
    
    # Verificar que Prometheus esté corriendo
    try:
        response = requests.get('http://localhost:9090/api/v1/status/config', timeout=5)
        if response.status_code == 200:
            print("✅ Prometheus está corriendo")
        else:
            print(f"⚠ Prometheus responde con status {response.status_code}")
    except Exception as e:
        print(f"❌ No se puede conectar a Prometheus: {e}")
        print("   Verifica que Prometheus esté corriendo en http://localhost:9090")
        return
    
    print()
    
    # Verificar targets
    print("Verificando targets (servicios scrapeados)...")
    try:
        response = requests.get('http://localhost:9090/api/v1/targets', timeout=5)
        if response.status_code == 200:
            data = response.json()
            targets = data.get('data', {}).get('activeTargets', [])
            
            print(f"   Total de targets: {len(targets)}")
            print()
            
            for target in targets:
                labels = target.get('labels', {})
                job = labels.get('job', 'unknown')
                health = target.get('health', 'unknown')
                last_error = target.get('lastError', '')
                
                status_icon = "✅" if health == "up" else "❌"
                print(f"   {status_icon} {job}: {health.upper()}")
                if last_error:
                    print(f"      Error: {last_error[:100]}")
        else:
            print(f"⚠ Error obteniendo targets: {response.status_code}")
    except Exception as e:
        print(f"❌ Error verificando targets: {e}")
    
    print()
    
    # Verificar métricas disponibles
    print("Verificando métricas disponibles...")
    try:
        # Verificar métricas del Risk Evaluator
        response = requests.get('http://localhost:9092/metrics', timeout=5)
        if response.status_code == 200:
            metrics = response.text
            ztna_metrics = [m for m in metrics.split('\n') if 'ztna' in m and not m.startswith('#')]
            print(f"   ✅ Risk Evaluator (9092): {len(ztna_metrics)} métricas ZTNA")
            if ztna_metrics:
                print(f"      Ejemplos: {', '.join(ztna_metrics[:3])}")
        else:
            print(f"   ❌ Risk Evaluator (9092): No responde")
    except Exception as e:
        print(f"   ❌ Risk Evaluator (9092): Error - {e}")
    
    try:
        # Verificar métricas del Audit Logger
        response = requests.get('http://localhost:9094/metrics', timeout=5)
        if response.status_code == 200:
            metrics = response.text
            ztna_metrics = [m for m in metrics.split('\n') if 'ztna' in m and not m.startswith('#')]
            print(f"   ✅ Audit Logger (9094): {len(ztna_metrics)} métricas ZTNA")
        else:
            print(f"   ❌ Audit Logger (9094): No responde")
    except Exception as e:
        print(f"   ❌ Audit Logger (9094): Error - {e}")
    
    print()
    
    # Verificar queries de ejemplo
    print("Verificando queries de ejemplo en Prometheus...")
    queries = [
        ('ztna_active_sessions', 'Sesiones activas'),
        ('ztna_risk_evaluations_total', 'Evaluaciones de riesgo'),
        ('ztna_requests_total', 'Requests totales'),
        ('ztna_auth_attempts_total', 'Intentos de autenticación')
    ]
    
    for query, name in queries:
        try:
            response = requests.get(
                f'http://localhost:9090/api/v1/query',
                params={'query': query},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                result = data.get('data', {}).get('result', [])
                if result:
                    print(f"   ✅ {name}: {len(result)} resultados")
                    # Mostrar un ejemplo
                    if result:
                        sample = result[0]
                        value = sample.get('value', [])
                        if len(value) > 1:
                            print(f"      Valor: {value[1]}")
                else:
                    print(f"   ⚠ {name}: Sin datos (métrica no existe o sin valores)")
            else:
                print(f"   ❌ {name}: Error {response.status_code}")
        except Exception as e:
            print(f"   ❌ {name}: Error - {e}")
    
    print()
    print("=" * 70)
    print("RECOMENDACIONES:")
    print("=" * 70)
    print()
    print("1. Si los targets están DOWN:")
    print("   - Verifica que los servicios ZTNA estén corriendo")
    print("   - Verifica que los puertos Prometheus estén accesibles")
    print("   - Revisa la configuración en monitoring/prometheus.yml")
    print()
    print("2. Si las métricas no tienen datos:")
    print("   - Ejecuta: python scripts/generate_test_data.py")
    print("   - O ejecuta: python scripts/generate_continuous_metrics.py 5")
    print()
    print("3. Verifica en Prometheus UI:")
    print("   - Abre: http://localhost:9090")
    print("   - Ve a: Status → Targets")
    print("   - Ve a: Graph y prueba queries como: ztna_active_sessions")
    print()

if __name__ == "__main__":
    check_prometheus_targets()


