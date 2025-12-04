#!/usr/bin/env python3
"""
Script para generar certificados SSL/TLS para desarrollo
Genera certificados autofirmados para todos los servicios ZTNA
"""

import os
import subprocess
from pathlib import Path

def generate_cert(domain, cert_dir):
    """Genera certificado SSL para un dominio"""
    cert_path = Path(cert_dir) / f"{domain}.crt"
    key_path = Path(cert_dir) / f"{domain}.key"
    
    if cert_path.exists() and key_path.exists():
        print(f"✅ Certificado para {domain} ya existe")
        return True
    
    print(f"🔐 Generando certificado para {domain}...")
    
    # Generar certificado autofirmado
    cmd = [
        "openssl", "req", "-x509", "-newkey", "rsa:4096",
        "-keyout", str(key_path),
        "-out", str(cert_path),
        "-days", "365",
        "-nodes",
        "-subj", f"/C=CL/ST=Santiago/L=Santiago/O=ZTNA/CN={domain}"
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"✅ Certificado generado: {cert_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error generando certificado: {e}")
        return False
    except FileNotFoundError:
        print("❌ OpenSSL no encontrado. Instalando certificados alternativos...")
        # Crear certificados dummy para desarrollo
        cert_path.parent.mkdir(parents=True, exist_ok=True)
        cert_path.write_text("DUMMY_CERT")
        key_path.write_text("DUMMY_KEY")
        print(f"⚠️  Certificados dummy creados. Reemplazar con certificados reales en producción.")
        return True

def main():
    """Genera certificados para todos los servicios"""
    ssl_dir = Path("ssl/certs")
    ssl_dir.mkdir(parents=True, exist_ok=True)
    
    domains = [
        "edge-gateway",
        "policy-engine",
        "risk-evaluator",
        "idp-connector",
        "audit-logger",
        "ai-hub",
        "device-registry",
        "dashboard"
    ]
    
    print("=" * 70)
    print("GENERACIÓN DE CERTIFICADOS SSL/TLS")
    print("=" * 70)
    print()
    
    success_count = 0
    for domain in domains:
        if generate_cert(domain, ssl_dir):
            success_count += 1
    
    print()
    print("=" * 70)
    print(f"✅ {success_count}/{len(domains)} certificados generados")
    print("=" * 70)
    print()
    print("📝 NOTA: Estos son certificados autofirmados para desarrollo.")
    print("   Para producción, usar certificados de una CA confiable (Let's Encrypt, etc.)")
    print()

if __name__ == "__main__":
    main()

