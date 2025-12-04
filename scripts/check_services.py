#!/usr/bin/env python3
"""
Script para verificar que todos los servicios ZTNA estén corriendo
"""

import requests
import time
import sys

def check_service(name, port, endpoint="/health"):
    """Verifica si un servicio está corriendo"""
    try:
        url = f"http://localhost:{port}{endpoint}"
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            return True, f"✓ {name} (puerto {port}): OK - Status {response.status_code}"
        else:
            return False, f"⚠ {name} (puerto {port}): Respuesta {response.status_code}"
    except requests.exceptions.ConnectionError:
        return False, f"✗ {name} (puerto {port}): No responde"
    except requests.exceptions.Timeout:
        return False, f"✗ {name} (puerto {port}): Timeout"
    except Exception as e:
        return False, f"✗ {name} (puerto {port}): Error - {str(e)[:50]}"

def main():
    """Función principal"""
    print("=" * 60)
    print("VERIFICACIÓN DE SERVICIOS ZTNA")
    print("=" * 60)
    print()
    
    services = [
        ("Policy Engine", 8001),
        ("Risk Evaluator", 8002),
        ("IdP Connector", 8003),
        ("Audit Logger", 8004),
        ("AI Intelligence Hub", 8005),
        ("Device Registry", 8006),
        ("Dashboard", 8007),
        ("Edge Gateway", 8000)
    ]
    
    results = []
    for name, port in services:
        status, message = check_service(name, port)
        results.append((status, message))
        print(message)
        time.sleep(0.5)  # Pequeña pausa entre checks
    
    print()
    print("=" * 60)
    
    all_ok = all(status for status, _ in results)
    if all_ok:
        print("✅ Todos los servicios están corriendo correctamente")
        return 0
    else:
        print("⚠ Algunos servicios no están respondiendo")
        return 1

if __name__ == "__main__":
    sys.exit(main())

