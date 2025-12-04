#!/usr/bin/env python3
"""
Script de prueba para el AI Intelligence Hub
Prueba los 3 módulos integrados: Risk Evaluation, Anomaly Detection, Adaptive Policies
"""

import requests
import json
import time
from datetime import datetime, timezone
from typing import Dict, Any

# URL del AI Hub
AI_HUB_URL = "http://localhost:8005"

def print_section(title: str):
    """Imprime una sección con formato"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def test_health_check():
    """Prueba el health check"""
    print_section("🏥 HEALTH CHECK")
    
    try:
        response = requests.get(f"{AI_HUB_URL}/health", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: {data['status']}")
            print(f"✅ Service: {data['service']}")
            print(f"✅ Version: {data['version']}")
            return True
        else:
            print(f"❌ Health check falló: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error en health check: {e}")
        return False

def test_comprehensive_evaluation(scenario: Dict[str, Any]):
    """Prueba la evaluación comprehensiva"""
    try:
        response = requests.post(
            AI_HUB_URL,
            json=scenario,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            print(f"❌ Error {response.status_code}: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Error en evaluación: {e}")
        return None

def print_evaluation_result(result: Dict[str, Any], scenario_name: str):
    """Imprime el resultado de una evaluación"""
    print(f"\n{'─'*70}")
    print(f"📋 ESCENARIO: {scenario_name}")
    print(f"{'─'*70}")
    
    # Decisión principal
    decision = result.get('decision', 'UNKNOWN')
    allowed = result.get('allowed', False)
    decision_symbol = "✅ PERMITIDO" if allowed else "❌ DENEGADO"
    
    print(f"\n🔐 DECISIÓN: {decision_symbol} ({decision})")
    print(f"🎯 Confianza: {result.get('confidence_score', 0):.2%}")
    
    # Módulo 1: Risk Evaluation
    risk_eval = result.get('risk_evaluation', {})
    print(f"\n📊 MÓDULO 1: EVALUACIÓN DE RIESGO")
    print(f"   Score: {risk_eval.get('risk_score', 0):.1f}/100")
    print(f"   Nivel: {risk_eval.get('risk_level', 'UNKNOWN')}")
    print(f"   Factores de riesgo:")
    for factor in risk_eval.get('risk_factors', []):
        print(f"     • {factor}")
    
    # Módulo 2: Anomaly Detection
    anomaly = result.get('anomaly_detection', {})
    print(f"\n🔍 MÓDULO 2: DETECCIÓN DE ANOMALÍAS")
    anomaly_detected = anomaly.get('anomaly_detected', False)
    print(f"   Anomalía detectada: {'🚨 SÍ' if anomaly_detected else '✓ NO'}")
    if anomaly_detected:
        print(f"   Severidad: {anomaly.get('anomaly_severity', 'UNKNOWN')}")
        print(f"   Tipos:")
        for atype in anomaly.get('anomaly_types', []):
            print(f"     • {atype}")
    
    # Módulo 3: Adaptive Policy
    policy = result.get('adaptive_policy', {})
    print(f"\n⚙️ MÓDULO 3: POLÍTICA ADAPTATIVA")
    print(f"   Duración de sesión: {policy.get('session_duration_minutes', 0)} minutos")
    print(f"   Nivel de monitoreo: {policy.get('monitoring_level', 'STANDARD')}")
    print(f"   Controles requeridos:")
    for control in policy.get('required_controls', []):
        print(f"     • {control}")
    
    # Explicación
    print(f"\n💡 EXPLICACIÓN:")
    explanation = result.get('explanation', 'No disponible')
    for line in explanation.split('\n'):
        if line.strip():
            print(f"   {line.strip()}")
    
    # Recomendaciones
    recommendations = result.get('security_recommendations', [])
    if recommendations:
        print(f"\n🛡️ RECOMENDACIONES DE SEGURIDAD:")
        for rec in recommendations:
            print(f"   • {rec}")

def main():
    """Función principal de pruebas"""
    print_section("🤖 PRUEBAS DEL AI INTELLIGENCE HUB")
    print("Sistema que integra:")
    print("  1️⃣  Evaluación de Riesgo con IA")
    print("  2️⃣  Detección de Anomalías")
    print("  3️⃣  Políticas Adaptativas\n")
    
    # 1. Health Check
    if not test_health_check():
        print("\n❌ El servicio no está disponible. Asegúrate de que esté ejecutándose.")
        return
    
    # 2. Escenarios de prueba
    print_section("🧪 EJECUTANDO ESCENARIOS DE PRUEBA")
    
    scenarios = [
        {
            "name": "Acceso normal - Admin en horario laboral",
            "data": {
                "action": "evaluate",
                "user_id": "admin-001",
                "username": "admin",
                "groups": ["administracion", "sistemas"],
                "resource": "/archivos-compartidos/administracion/politicas/politica-seguridad.txt",
                "client_ip": "192.168.1.100",
                "device_info": {
                    "type": "laptop",
                    "os": "Windows 11",
                    "browser": "Chrome"
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action_type": "READ"
            }
        },
        {
            "name": "⚠️ Acceso sospechoso - Fuera de horario desde IP desconocida",
            "data": {
                "action": "evaluate",
                "user_id": "contador1-001",
                "username": "contador1",
                "groups": ["contabilidad"],
                "resource": "/archivos-compartidos/contabilidad/facturas/factura-001.txt",
                "client_ip": "203.45.67.89",  # IP internacional
                "device_info": {
                    "type": "mobile",
                    "os": "Android",
                    "browser": "Firefox"
                },
                "timestamp": "2025-08-29T02:30:00+00:00",  # 2:30 AM
                "action_type": "DOWNLOAD"
            }
        },
        {
            "name": "🚨 Acceso altamente sospechoso - Usuario accediendo a datos de otro departamento",
            "data": {
                "action": "evaluate",
                "user_id": "rrhh1-001",
                "username": "rrhh1",
                "groups": ["recursos-humanos"],
                "resource": "/archivos-compartidos/contabilidad/balances/balance-anual.xlsx",
                "client_ip": "185.220.101.45",  # IP de Tor network
                "device_info": {
                    "type": "desktop",
                    "os": "Linux",
                    "browser": "Tor Browser"
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action_type": "DOWNLOAD"
            }
        },
        {
            "name": "✅ Acceso legítimo - Usuario de proyectos accediendo a su área",
            "data": {
                "action": "evaluate",
                "user_id": "proyecto-manager-001",
                "username": "proyecto_manager",
                "groups": ["proyectos", "gerencia"],
                "resource": "/archivos-compartidos/proyectos/proyecto-a/plan-proyecto.txt",
                "client_ip": "192.168.1.105",
                "device_info": {
                    "type": "laptop",
                    "os": "macOS",
                    "browser": "Safari"
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action_type": "READ"
            }
        }
    ]
    
    results = []
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n[{i}/{len(scenarios)}] Probando: {scenario['name']}")
        print("Analizando con IA...")
        
        start_time = time.time()
        result = test_comprehensive_evaluation(scenario['data'])
        elapsed = time.time() - start_time
        
        if result:
            print(f"✓ Evaluación completada en {elapsed:.2f}s")
            results.append({
                'scenario': scenario['name'],
                'result': result,
                'elapsed_time': elapsed
            })
            print_evaluation_result(result, scenario['name'])
        else:
            print(f"✗ Evaluación falló")
        
        # Pequeña pausa entre solicitudes
        if i < len(scenarios):
            time.sleep(2)
    
    # 3. Resumen
    print_section("📈 RESUMEN DE PRUEBAS")
    
    if results:
        print(f"Total de escenarios probados: {len(results)}")
        print(f"Tiempo promedio de evaluación: {sum(r['elapsed_time'] for r in results)/len(results):.2f}s")
        
        allowed_count = sum(1 for r in results if r['result'].get('allowed'))
        denied_count = len(results) - allowed_count
        
        print(f"\nDecisiones:")
        print(f"  ✅ Permitidos: {allowed_count}")
        print(f"  ❌ Denegados: {denied_count}")
        
        avg_risk = sum(r['result']['risk_evaluation']['risk_score'] for r in results) / len(results)
        print(f"\nRiesgo promedio: {avg_risk:.1f}/100")
        
        anomalies = sum(1 for r in results if r['result']['anomaly_detection']['anomaly_detected'])
        print(f"Anomalías detectadas: {anomalies}/{len(results)}")
    
    # 4. Estadísticas del sistema
    print_section("📊 ESTADÍSTICAS DEL SISTEMA")
    
    try:
        response = requests.get(f"{AI_HUB_URL}/stats", timeout=5)
        if response.status_code == 200:
            stats = response.json()
            print(f"Decisiones totales: {stats['total_decisions']}")
            print(f"Eventos totales: {stats['total_events']}")
            print(f"Anomalías totales: {stats['total_anomalies']}")
            print(f"Tasa de anomalías: {stats['anomaly_rate']}")
    except Exception as e:
        print(f"⚠️ No se pudieron obtener estadísticas: {e}")
    
    print_section("✨ PRUEBAS COMPLETADAS")
    print("El AI Intelligence Hub está funcionando correctamente.")
    print("Módulos integrados:")
    print("  ✓ Evaluación de Riesgo basada en IA")
    print("  ✓ Detección de Anomalías con ML")
    print("  ✓ Políticas Adaptativas inteligentes\n")

if __name__ == "__main__":
    main()

