#!/usr/bin/env python3
"""
Script para probar que HTTPS funciona correctamente
"""

import requests
import sys
from urllib3.exceptions import InsecureRequestWarning
import urllib3

# Deshabilitar advertencias de certificados autofirmados
urllib3.disable_warnings(InsecureRequestWarning)

def test_https_endpoint(url, service_name):
    """Prueba un endpoint HTTPS"""
    print(f"🔍 Probando {service_name} ({url})...")
    
    try:
        response = requests.get(url, verify=False, timeout=5)
        if response.status_code == 200:
            print(f"   ✅ HTTPS funciona correctamente")
            print(f"   Status: {response.status_code}")
            try:
                data = response.json()
                print(f"   Respuesta: {data.get('status', 'OK')}")
            except:
                print(f"   Respuesta: {response.text[:100]}")
            return True
        else:
            print(f"   ⚠️  HTTPS responde pero con status {response.status_code}")
            return False
    except requests.exceptions.SSLError as e:
        print(f"   ❌ Error SSL: {e}")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"   ❌ No se puede conectar: {e}")
        print(f"   💡 ¿El servicio está ejecutándose?")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def test_http_redirect(url, service_name):
    """Prueba redirección HTTP a HTTPS"""
    print(f"🔍 Probando redirección HTTP → HTTPS ({url})...")
    
    try:
        response = requests.get(url, allow_redirects=False, timeout=5)
        if response.status_code == 301 or response.status_code == 302:
            location = response.headers.get('Location', '')
            if 'https://' in location:
                print(f"   ✅ Redirección HTTP → HTTPS funciona")
                print(f"   Redirige a: {location}")
                return True
            else:
                print(f"   ⚠️  Redirección pero no a HTTPS")
                return False
        else:
            print(f"   ⚠️  No hay redirección (status {response.status_code})")
            print(f"   💡 FORCE_HTTPS puede estar deshabilitado")
            return False
    except requests.exceptions.ConnectionError as e:
        print(f"   ❌ No se puede conectar: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

def main():
    """Función principal"""
    print("=" * 70)
    print("PRUEBA DE CONFIGURACIÓN HTTPS")
    print("=" * 70)
    print()
    
    services = [
        {
            'name': 'Edge Gateway',
            'https_url': 'https://localhost:8000/health',
            'http_url': 'http://localhost:8000/health'
        },
        {
            'name': 'IdP Connector',
            'https_url': 'https://localhost:8003/health',
            'http_url': 'http://localhost:8003/health'
        }
    ]
    
    results = []
    
    for service in services:
        print(f"📡 {service['name']}")
        print()
        
        # Probar HTTPS
        https_ok = test_https_endpoint(service['https_url'], service['name'])
        print()
        
        # Probar redirección HTTP
        redirect_ok = test_http_redirect(service['http_url'], service['name'])
        print()
        
        results.append({
            'service': service['name'],
            'https': https_ok,
            'redirect': redirect_ok
        })
        
        print("-" * 70)
        print()
    
    # Resumen
    print("=" * 70)
    print("RESUMEN")
    print("=" * 70)
    print()
    
    all_ok = True
    for result in results:
        status = "✅" if result['https'] else "❌"
        redirect_status = "✅" if result['redirect'] else "⚠️"
        print(f"{status} {result['service']}: HTTPS {'OK' if result['https'] else 'FALLO'}")
        print(f"{redirect_status} {result['service']}: Redirección {'OK' if result['redirect'] else 'NO CONFIGURADA'}")
        if not result['https']:
            all_ok = False
    
    print()
    if all_ok:
        print("✅ Todos los servicios HTTPS funcionan correctamente")
        print()
        print("📋 Próximos pasos:")
        print("   - Los servicios están listos para producción")
        print("   - Para producción, reemplazar certificados autofirmados")
        print("   - Considerar usar Let's Encrypt para certificados públicos")
    else:
        print("❌ Algunos servicios tienen problemas")
        print()
        print("💡 Soluciones:")
        print("   1. Verificar que los servicios están ejecutándose")
        print("   2. Verificar variables de entorno SSL")
        print("   3. Verificar que los certificados existen")
        print("   4. Revisar logs de los servicios")
    
    print("=" * 70)
    
    return 0 if all_ok else 1

if __name__ == "__main__":
    sys.exit(main())

