#!/usr/bin/env python3
"""
Script para configurar SSL/TLS en el sistema ZTNA
Genera certificados y configura variables de entorno
"""

import os
import sys
import subprocess
from pathlib import Path
import shutil

def check_openssl():
    """Verifica si OpenSSL está instalado"""
    try:
        result = subprocess.run(['openssl', 'version'], 
                              capture_output=True, text=True, check=True)
        print(f"✅ OpenSSL encontrado: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ OpenSSL no encontrado")
        print("   Instala OpenSSL desde: https://slproweb.com/products/Win32OpenSSL.html")
        print("   O usa Git Bash que incluye OpenSSL")
        return False

def generate_certificate(domain, cert_dir, key_size=4096, days=365):
    """Genera un certificado SSL autofirmado"""
    cert_path = cert_dir / f"{domain}.crt"
    key_path = cert_dir / f"{domain}.key"
    
    if cert_path.exists() and key_path.exists():
        print(f"⚠️  Certificado para {domain} ya existe")
        response = input("¿Sobrescribir? (s/N): ").strip().lower()
        if response != 's':
            return True
    
    print(f"🔐 Generando certificado para {domain}...")
    
    # Crear configuración OpenSSL
    config_path = cert_dir / f"{domain}.conf"
    config_content = f"""[req]
default_bits = {key_size}
prompt = no
default_md = sha256
distinguished_name = dn
req_extensions = v3_req
x509_extensions = v3_req

[dn]
C = CL
ST = Santiago
L = Santiago
O = ZTNA System
OU = IT Security
CN = {domain}
emailAddress = admin@{domain}

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
subjectAltName = @alt_names

[alt_names]
DNS.1 = {domain}
DNS.2 = *.{domain}
DNS.3 = localhost
DNS.4 = *.localhost
IP.1 = 127.0.0.1
IP.2 = ::1
"""
    
    config_path.write_text(config_content)
    
    # Generar clave privada
    try:
        subprocess.run([
            'openssl', 'genrsa', '-out', str(key_path), str(key_size)
        ], check=True, capture_output=True)
        print(f"   ✅ Clave privada generada")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Error generando clave: {e}")
        return False
    
    # Generar certificado
    try:
        subprocess.run([
            'openssl', 'req', '-new', '-x509',
            '-key', str(key_path),
            '-out', str(cert_path),
            '-days', str(days),
            '-config', str(config_path)
        ], check=True, capture_output=True)
        print(f"   ✅ Certificado generado")
        
        # Configurar permisos (en Windows no es crítico, pero lo intentamos)
        try:
            os.chmod(key_path, 0o600)
            os.chmod(cert_path, 0o644)
        except:
            pass  # En Windows puede fallar, no es crítico
        
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ Error generando certificado: {e}")
        return False

def create_env_file():
    """Crea o actualiza archivo .env con configuración SSL"""
    env_file = Path('.env')
    env_example = Path('env.example')
    
    # Leer configuración existente
    env_vars = {}
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
    
    # Actualizar variables SSL
    ssl_dir = Path('ssl/certs').absolute()
    
    env_vars['EDGE_GATEWAY_SSL_ENABLED'] = 'true'
    env_vars['EDGE_GATEWAY_SSL_CERT'] = str(ssl_dir / 'edge-gateway.crt')
    env_vars['EDGE_GATEWAY_SSL_KEY'] = str(ssl_dir / 'edge-gateway.key')
    env_vars['EDGE_GATEWAY_PORT'] = '8000'
    
    env_vars['IDP_CONNECTOR_SSL_ENABLED'] = 'true'
    env_vars['IDP_CONNECTOR_SSL_CERT'] = str(ssl_dir / 'idp-connector.crt')
    env_vars['IDP_CONNECTOR_SSL_KEY'] = str(ssl_dir / 'idp-connector.key')
    
    env_vars['FORCE_HTTPS'] = 'true'
    
    # Escribir archivo .env
    lines = []
    if env_example.exists():
        with open(env_example, 'r') as f:
            for line in f:
                if '=' in line and not line.strip().startswith('#'):
                    key = line.split('=')[0].strip()
                    if key in env_vars:
                        lines.append(f"{key}={env_vars[key]}\n")
                    else:
                        lines.append(line)
                else:
                    lines.append(line)
    else:
        # Crear desde cero
        for key, value in env_vars.items():
            lines.append(f"{key}={value}\n")
    
    with open(env_file, 'w') as f:
        f.writelines(lines)
    
    print(f"✅ Archivo .env actualizado con configuración SSL")

def main():
    """Función principal"""
    print("=" * 70)
    print("CONFIGURACIÓN SSL/TLS PARA SISTEMA ZTNA")
    print("=" * 70)
    print()
    
    # Verificar OpenSSL
    if not check_openssl():
        print()
        print("💡 Alternativa: Puedes usar Git Bash que incluye OpenSSL")
        print("   O descargar OpenSSL para Windows desde:")
        print("   https://slproweb.com/products/Win32OpenSSL.html")
        return 1
    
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
        print("4. Verificar que HTTPS funciona:")
        print("   curl -k https://localhost:8000/health")
        print()
        print("⚠️  NOTA: Estos son certificados autofirmados para desarrollo.")
        print("   Para producción, usar certificados de Let's Encrypt o CA confiable.")
        print()
        
        return 0
    else:
        print("❌ Error generando algunos certificados")
        return 1

if __name__ == "__main__":
    sys.exit(main())

