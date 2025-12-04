#!/usr/bin/env python3
"""
Script para configurar SSL/TLS en el sistema ZTNA usando Python puro
No requiere OpenSSL instalado - usa la biblioteca cryptography
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend

def generate_certificate(domain, cert_dir, key_size=4096, days=365):
    """Genera un certificado SSL autofirmado usando Python"""
    cert_path = cert_dir / f"{domain}.crt"
    key_path = cert_dir / f"{domain}.key"
    
    if cert_path.exists() and key_path.exists():
        print(f"⚠️  Certificado para {domain} ya existe")
        response = input("¿Sobrescribir? (s/N): ").strip().lower()
        if response != 's':
            return True
    
    print(f"🔐 Generando certificado para {domain}...")
    
    try:
        # Generar clave privada
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
            backend=default_backend()
        )
        print(f"   ✅ Clave privada generada ({key_size} bits)")
        
        # Crear certificado
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "CL"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Santiago"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "Santiago"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "ZTNA System"),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, "IT Security"),
            x509.NameAttribute(NameOID.COMMON_NAME, domain),
        ])
        
        cert = x509.CertificateBuilder().subject_name(
            subject
        ).issuer_name(
            issuer
        ).public_key(
            private_key.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            datetime.utcnow()
        ).not_valid_after(
            datetime.utcnow() + timedelta(days=days)
        ).add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName(domain),
                x509.DNSName(f"*.{domain}"),
                x509.DNSName("localhost"),
                x509.DNSName("*.localhost"),
                x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
                x509.IPAddress(ipaddress.IPv6Address("::1")),
            ]),
            critical=False,
        ).add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_encipherment=True,
                content_commitment=True,
                key_agreement=False,
                data_encipherment=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        ).sign(private_key, hashes.SHA256(), default_backend())
        
        # Guardar clave privada
        with open(key_path, 'wb') as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))
        print(f"   ✅ Clave privada guardada: {key_path}")
        
        # Guardar certificado
        with open(cert_path, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        print(f"   ✅ Certificado guardado: {cert_path}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error generando certificado: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_env_file():
    """Crea o actualiza archivo .env con configuración SSL"""
    env_file = Path('.env')
    env_example = Path('env.example')
    
    # Leer configuración existente
    env_vars = {}
    existing_lines = []
    
    if env_file.exists():
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                existing_lines.append(line)
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    
    # Actualizar variables SSL
    ssl_dir = Path('ssl/certs').absolute()
    
    # Usar rutas relativas para mejor portabilidad
    ssl_dir_rel = Path('ssl/certs')
    
    env_vars['EDGE_GATEWAY_SSL_ENABLED'] = 'true'
    env_vars['EDGE_GATEWAY_SSL_CERT'] = str(ssl_dir_rel / 'edge-gateway.crt').replace('\\', '/')
    env_vars['EDGE_GATEWAY_SSL_KEY'] = str(ssl_dir_rel / 'edge-gateway.key').replace('\\', '/')
    if 'EDGE_GATEWAY_PORT' not in env_vars:
        env_vars['EDGE_GATEWAY_PORT'] = '8000'
    
    env_vars['IDP_CONNECTOR_SSL_ENABLED'] = 'true'
    env_vars['IDP_CONNECTOR_SSL_CERT'] = str(ssl_dir_rel / 'idp-connector.crt').replace('\\', '/')
    env_vars['IDP_CONNECTOR_SSL_KEY'] = str(ssl_dir_rel / 'idp-connector.key').replace('\\', '/')
    
    env_vars['FORCE_HTTPS'] = 'true'
    
    # Escribir archivo .env actualizado
    new_lines = []
    updated_keys = set()
    
    # Actualizar líneas existentes
    for line in existing_lines:
        line_stripped = line.strip()
        if line_stripped and not line_stripped.startswith('#') and '=' in line_stripped:
            key = line_stripped.split('=')[0].strip()
            if key in env_vars:
                new_lines.append(f"{key}={env_vars[key]}\n")
                updated_keys.add(key)
            else:
                new_lines.append(line)
        else:
            new_lines.append(line)
    
    # Agregar variables nuevas al final
    if updated_keys:
        new_lines.append("\n# ============================================================================\n")
        new_lines.append("# CONFIGURACIÓN SSL/TLS\n")
        new_lines.append("# ============================================================================\n")
    
    for key in ['EDGE_GATEWAY_SSL_ENABLED', 'EDGE_GATEWAY_SSL_CERT', 'EDGE_GATEWAY_SSL_KEY',
                'IDP_CONNECTOR_SSL_ENABLED', 'IDP_CONNECTOR_SSL_CERT', 'IDP_CONNECTOR_SSL_KEY',
                'FORCE_HTTPS']:
        if key not in updated_keys:
            new_lines.append(f"{key}={env_vars[key]}\n")
    
    with open(env_file, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print(f"✅ Archivo .env actualizado con configuración SSL")

def main():
    """Función principal"""
    print("=" * 70)
    print("CONFIGURACIÓN SSL/TLS PARA SISTEMA ZTNA (Python Puro)")
    print("=" * 70)
    print()
    
    # Verificar que cryptography está instalado
    try:
        import ipaddress
    except ImportError:
        print("❌ Módulo 'ipaddress' no encontrado")
        print("   Instala con: pip install ipaddress")
        return 1
    
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes
    except ImportError:
        print("❌ Biblioteca 'cryptography' no encontrada")
        print("   Instala con: pip install cryptography")
        return 1
    
    print("✅ Biblioteca cryptography disponible")
    print()
    
    # Crear directorio de certificados
    cert_dir = Path('ssl/certs')
    cert_dir.mkdir(parents=True, exist_ok=True)
    print(f"📁 Directorio de certificados: {cert_dir.absolute()}")
    print()
    
    # Servicios que necesitan certificados
    services = [
        ('edge-gateway', 'Edge Gateway'),
        ('idp-connector', 'IdP Connector'),
    ]
    
    print("Generando certificados para servicios principales...")
    print()
    
    success_count = 0
    for domain, name in services:
        if generate_certificate(domain, cert_dir):
            success_count += 1
        print()
    
    if success_count == len(services):
        print("=" * 70)
        print(f"✅ {success_count}/{len(services)} certificados generados exitosamente")
        print("=" * 70)
        print()
        
        # Crear archivo .env
        create_env_file()
        print()
        
        print("📋 PRÓXIMOS PASOS:")
        print()
        print("1. Verificar que los certificados se generaron correctamente:")
        print(f"   - {cert_dir / 'edge-gateway.crt'}")
        print(f"   - {cert_dir / 'edge-gateway.key'}")
        print(f"   - {cert_dir / 'idp-connector.crt'}")
        print(f"   - {cert_dir / 'idp-connector.key'}")
        print()
        print("2. El archivo .env ha sido actualizado con la configuración SSL")
        print()
        print("3. Para habilitar HTTPS, reinicia los servicios:")
        print("   docker-compose restart edge-gateway idp-connector")
        print()
        print("   O si ejecutas directamente:")
        print("   - Configura las variables de entorno antes de iniciar")
        print("   - Los servicios detectarán automáticamente los certificados")
        print()
        print("4. Verificar que HTTPS funciona:")
        print("   curl -k https://localhost:8000/health")
        print("   curl -k https://localhost:8003/health")
        print()
        print("⚠️  NOTA: Estos son certificados autofirmados para desarrollo.")
        print("   Para producción, usar certificados de Let's Encrypt o CA confiable.")
        print()
        print("💡 Para aceptar certificados autofirmados en navegador:")
        print("   - Chrome/Edge: Ignorar advertencia y continuar")
        print("   - Firefox: Agregar excepción de seguridad")
        print()
        
        return 0
    else:
        print("❌ Error generando algunos certificados")
        return 1

if __name__ == "__main__":
    import ipaddress
    sys.exit(main())

