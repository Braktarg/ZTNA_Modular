#!/usr/bin/env python3
"""
Script para verificar la configuración SSL/TLS
"""

import os
from pathlib import Path
from cryptography import x509
from datetime import datetime

def verify_certificate(cert_path):
    """Verifica un certificado SSL"""
    if not cert_path.exists():
        print(f"❌ Certificado no encontrado: {cert_path}")
        return False
    
    try:
        cert_data = cert_path.read_bytes()
        cert = x509.load_pem_x509_certificate(cert_data)
        
        print(f"✅ Certificado válido: {cert_path.name}")
        print(f"   Sujeto: {cert.subject.rfc4514_string()}")
        print(f"   Emisor: {cert.issuer.rfc4514_string()}")
        print(f"   Válido desde: {cert.not_valid_before}")
        print(f"   Válido hasta: {cert.not_valid_after}")
        print(f"   Serial: {cert.serial_number}")
        
        # Verificar si está expirado
        now = datetime.utcnow()
        if now > cert.not_valid_after.replace(tzinfo=None):
            print(f"   ⚠️  CERTIFICADO EXPIRADO")
            return False
        elif now < cert.not_valid_before.replace(tzinfo=None):
            print(f"   ⚠️  Certificado aún no válido")
            return False
        
        return True
    except Exception as e:
        print(f"❌ Error leyendo certificado: {e}")
        return False

def verify_key(key_path):
    """Verifica una clave privada"""
    if not key_path.exists():
        print(f"❌ Clave no encontrada: {key_path}")
        return False
    
    try:
        from cryptography.hazmat.primitives import serialization
        key_data = key_path.read_bytes()
        key = serialization.load_pem_private_key(key_data, password=None)
        print(f"✅ Clave privada válida: {key_path.name}")
        print(f"   Tamaño: {key.key_size} bits")
        return True
    except Exception as e:
        print(f"❌ Error leyendo clave: {e}")
        return False

def main():
    """Función principal"""
    print("=" * 70)
    print("VERIFICACIÓN DE CONFIGURACIÓN SSL/TLS")
    print("=" * 70)
    print()
    
    cert_dir = Path('ssl/certs')
    
    if not cert_dir.exists():
        print("❌ Directorio de certificados no existe")
        return 1
    
    print(f"📁 Directorio: {cert_dir.absolute()}")
    print()
    
    # Verificar certificados
    certificates = [
        ('edge-gateway', 'Edge Gateway'),
        ('idp-connector', 'IdP Connector'),
    ]
    
    all_ok = True
    for domain, name in certificates:
        print(f"Verificando {name} ({domain})...")
        cert_path = cert_dir / f"{domain}.crt"
        key_path = cert_dir / f"{domain}.key"
        
        cert_ok = verify_certificate(cert_path)
        key_ok = verify_key(key_path)
        
        if cert_ok and key_ok:
            print(f"   ✅ {name} configurado correctamente")
        else:
            print(f"   ❌ {name} tiene problemas")
            all_ok = False
        print()
    
    # Verificar variables de entorno
    print("Verificando variables de entorno...")
    env_file = Path('.env')
    if env_file.exists():
        with open(env_file, 'r') as f:
            content = f.read()
            if 'EDGE_GATEWAY_SSL_ENABLED=true' in content:
                print("   ✅ EDGE_GATEWAY_SSL_ENABLED configurado")
            else:
                print("   ⚠️  EDGE_GATEWAY_SSL_ENABLED no configurado")
                all_ok = False
            
            if 'IDP_CONNECTOR_SSL_ENABLED=true' in content:
                print("   ✅ IDP_CONNECTOR_SSL_ENABLED configurado")
            else:
                print("   ⚠️  IDP_CONNECTOR_SSL_ENABLED no configurado")
                all_ok = False
            
            if 'FORCE_HTTPS=true' in content:
                print("   ✅ FORCE_HTTPS configurado")
            else:
                print("   ⚠️  FORCE_HTTPS no configurado")
    else:
        print("   ⚠️  Archivo .env no encontrado")
        all_ok = False
    
    print()
    print("=" * 70)
    if all_ok:
        print("✅ Configuración SSL/TLS completa y válida")
        print()
        print("📋 Próximos pasos:")
        print("   1. Reiniciar servicios para aplicar HTTPS")
        print("   2. Verificar acceso: curl -k https://localhost:8000/health")
    else:
        print("❌ Hay problemas con la configuración SSL/TLS")
        print("   Ejecuta: python scripts/configurar_ssl_python.py")
    print("=" * 70)
    
    return 0 if all_ok else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())

