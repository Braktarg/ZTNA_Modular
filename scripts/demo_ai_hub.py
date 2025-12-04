#!/usr/bin/env python3
"""
Demo del AI Intelligence Hub - Sin API key requerida
Muestra cómo funcionaría el sistema con respuestas simuladas
"""

import json
import time
from datetime import datetime, timezone

def print_section(title: str, color: str = "cyan"):
    """Imprime una sección con formato"""
    colors = {
        "cyan": "\033[96m",
        "green": "\033[92m",
        "yellow": "\033[93m",
        "red": "\033[91m",
        "reset": "\033[0m"
    }
    print(f"\n{colors.get(color, colors['cyan'])}{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}{colors['reset']}\n")

def simulate_ai_evaluation(request_data: dict) -> dict:
    """Simula una evaluación del AI Hub"""
    
    # Simular análisis basado en el contexto
    user = request_data.get('username', 'unknown')
    resource = request_data.get('resource', '')
    ip = request_data.get('client_ip', '')
    hour = int(request_data.get('timestamp', '2025-08-28T14:00:00Z')[11:13])
    
    # Lógica simple de evaluación
    risk_score = 20.0
    anomalies = []
    
    # Factores de riesgo
    if hour < 7 or hour > 20:
        risk_score += 25
        anomalies.append("Horario fuera de lo normal")
    
    if not ip.startswith("192.168"):
        risk_score += 20
        anomalies.append("Acceso desde IP externa")
    
    if "/contabilidad/" in resource and "contabilidad" not in str(request_data.get('groups', [])):
        risk_score += 30
        anomalies.append("Acceso a recurso fuera de su departamento")
    
    # Determinar nivel de riesgo
    if risk_score < 30:
        risk_level = "LOW"
    elif risk_score < 60:
        risk_level = "MEDIUM"
    elif risk_score < 80:
        risk_level = "HIGH"
    else:
        risk_level = "CRITICAL"
    
    # Decisión de política
    if risk_score < 50:
        decision = "ALLOW"
        controls = ["standard_access"]
        session_duration = 480
    elif risk_score < 70:
        decision = "ALLOW_WITH_CONDITIONS"
        controls = ["require_mfa", "enhanced_monitoring"]
        session_duration = 120
    else:
        decision = "DENY"
        controls = ["require_manager_approval", "security_review"]
        session_duration = 0
    
    # Generar explicación
    if decision == "ALLOW":
        explanation = f"Acceso permitido para {user}. Perfil de bajo riesgo, comportamiento normal."
    elif decision == "ALLOW_WITH_CONDITIONS":
        explanation = f"Acceso permitido con condiciones para {user}. Se detectaron factores de riesgo medio: {', '.join(anomalies)}. Se requieren controles adicionales."
    else:
        explanation = f"⛔ Acceso DENEGADO para {user}. Nivel de riesgo crítico detectado: {', '.join(anomalies)}."
    
    return {
        "allowed": decision != "DENY",
        "decision": decision,
        "risk_evaluation": {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "risk_factors": anomalies if anomalies else ["Sin factores de riesgo significativos"]
        },
        "anomaly_detection": {
            "anomaly_detected": len(anomalies) > 0,
            "anomaly_types": anomalies,
            "anomaly_severity": "HIGH" if len(anomalies) > 2 else "MEDIUM" if len(anomalies) > 0 else "NONE"
        },
        "adaptive_policy": {
            "required_controls": controls,
            "session_duration_minutes": session_duration,
            "monitoring_level": "MAXIMUM" if risk_score > 70 else "ENHANCED" if risk_score > 40 else "STANDARD"
        },
        "confidence_score": 0.85,
        "explanation": explanation,
        "security_recommendations": [
            "Verificar identidad del usuario",
            "Monitorear actividad de la sesión"
        ] if risk_score > 40 else [],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ai_model": "DEMO-MODE (simulado)"
    }

def main():
    """Ejecuta demo del AI Hub"""
    
    print_section("🤖 DEMO: AI INTELLIGENCE HUB", "cyan")
    print("Este es un modo de demostración que simula el funcionamiento del AI Hub")
    print("sin necesidad de una API key de OpenAI.\n")
    print("El sistema real usa GPT-4 para análisis más sofisticados.\n")
    
    # Escenarios de prueba
    scenarios = [
        {
            "name": "✅ Caso 1: Acceso Normal",
            "data": {
                "username": "admin",
                "groups": ["administracion", "sistemas"],
                "resource": "/archivos-compartidos/administracion/politicas/politica-seguridad.txt",
                "client_ip": "192.168.1.100",
                "timestamp": "2025-08-28T14:00:00Z"
            }
        },
        {
            "name": "⚠️ Caso 2: Acceso con Riesgo Medio",
            "data": {
                "username": "contador1",
                "groups": ["contabilidad"],
                "resource": "/archivos-compartidos/contabilidad/facturas/factura-001.pdf",
                "client_ip": "203.45.67.89",
                "timestamp": "2025-08-28T19:30:00Z"
            }
        },
        {
            "name": "🚨 Caso 3: Acceso Sospechoso",
            "data": {
                "username": "rrhh1",
                "groups": ["recursos-humanos"],
                "resource": "/archivos-compartidos/contabilidad/balances/balance-anual.xlsx",
                "client_ip": "185.220.101.45",
                "timestamp": "2025-08-29T02:30:00Z"
            }
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print_section(f"Escenario {i}: {scenario['name']}", "yellow")
        
        print(f"👤 Usuario: {scenario['data']['username']}")
        print(f"🔑 Grupos: {', '.join(scenario['data']['groups'])}")
        print(f"📁 Recurso: {scenario['data']['resource']}")
        print(f"🌐 IP: {scenario['data']['client_ip']}")
        print(f"⏰ Hora: {scenario['data']['timestamp'][11:16]}")
        
        print("\n⏳ Analizando con AI Intelligence Hub (simulado)...\n")
        time.sleep(1)
        
        result = simulate_ai_evaluation(scenario['data'])
        
        # Mostrar resultados
        decision_symbol = "✅ PERMITIDO" if result['allowed'] else "❌ DENEGADO"
        print(f"🔐 DECISIÓN: {decision_symbol} ({result['decision']})")
        print(f"🎯 Confianza: {result['confidence_score']:.0%}")
        
        # Módulo 1: Risk Evaluation
        risk = result['risk_evaluation']
        print(f"\n📊 MÓDULO 1: EVALUACIÓN DE RIESGO")
        print(f"   Score: {risk['risk_score']:.1f}/100")
        print(f"   Nivel: {risk['risk_level']}")
        print(f"   Factores:")
        for factor in risk['risk_factors']:
            print(f"     • {factor}")
        
        # Módulo 2: Anomaly Detection
        anomaly = result['anomaly_detection']
        print(f"\n🔍 MÓDULO 2: DETECCIÓN DE ANOMALÍAS")
        anomaly_detected = anomaly['anomaly_detected']
        print(f"   Anomalía detectada: {'🚨 SÍ' if anomaly_detected else '✓ NO'}")
        if anomaly_detected:
            print(f"   Severidad: {anomaly['anomaly_severity']}")
            print(f"   Tipos:")
            for atype in anomaly['anomaly_types']:
                print(f"     • {atype}")
        
        # Módulo 3: Adaptive Policy
        policy = result['adaptive_policy']
        print(f"\n⚙️ MÓDULO 3: POLÍTICA ADAPTATIVA")
        print(f"   Duración de sesión: {policy['session_duration_minutes']} minutos")
        print(f"   Nivel de monitoreo: {policy['monitoring_level']}")
        print(f"   Controles requeridos:")
        for control in policy['required_controls']:
            print(f"     • {control}")
        
        # Explicación
        print(f"\n💡 EXPLICACIÓN:")
        print(f"   {result['explanation']}")
        
        if result['security_recommendations']:
            print(f"\n🛡️ RECOMENDACIONES:")
            for rec in result['security_recommendations']:
                print(f"   • {rec}")
        
        input("\nPresiona Enter para continuar...")
    
    # Resumen final
    print_section("📈 RESUMEN DE LA DEMOSTRACIÓN", "green")
    print("✅ Has visto cómo el AI Intelligence Hub integra 3 módulos:")
    print("   1️⃣  Evaluación de Riesgo (scoring 0-100)")
    print("   2️⃣  Detección de Anomalías (análisis de patrones)")
    print("   3️⃣  Políticas Adaptativas (decisiones inteligentes)")
    print("\n🎯 En modo REAL con OpenAI GPT-4:")
    print("   • Análisis contextual más profundo")
    print("   • Detección de patrones complejos")
    print("   • Explicaciones en lenguaje natural más sofisticadas")
    print("   • Aprendizaje de comportamiento del usuario")
    print("\n💰 Costo estimado por evaluación:")
    print("   • GPT-4 Turbo: ~$0.020")
    print("   • GPT-3.5 Turbo: ~$0.001")
    print("\n📚 Para ejecutar el sistema real:")
    print("   1. Obtén una API key de OpenAI: https://platform.openai.com/api-keys")
    print("   2. Configura: $env:OPENAI_API_KEY=\"tu-key\"")
    print("   3. Ejecuta: python -m ai_intelligence_hub.main")
    print("\n✨ ¡Gracias por probar el demo del AI Intelligence Hub!")

if __name__ == "__main__":
    main()

