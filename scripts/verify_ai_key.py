#!/usr/bin/env python3
"""Verifica que la API key esté configurada"""

import json
import os
from pathlib import Path

print("Verificando configuración de API Key...")
print("=" * 60)

# Verificar variable de entorno
env_key = os.getenv('OPENAI_API_KEY')
if env_key:
    print("✅ API Key encontrada en variable de entorno")
    print(f"   Longitud: {len(env_key)} caracteres")
else:
    print("❌ API Key NO encontrada en variable de entorno")

# Verificar archivo de configuración
config_file = Path('config/ai_hub_config.json')
if config_file.exists():
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
            file_key = config.get('openai_api_key', '').strip()
            if file_key:
                print("✅ API Key encontrada en archivo de configuración")
                print(f"   Archivo: {config_file}")
                print(f"   Longitud: {len(file_key)} caracteres")
            else:
                print("⚠ Archivo de configuración existe pero está vacío")
    except Exception as e:
        print(f"❌ Error leyendo archivo de configuración: {e}")
else:
    print("❌ Archivo de configuración no encontrado")

print("=" * 60)

if env_key or (config_file.exists() and file_key):
    print("✅ API Key configurada - El AI Hub debería funcionar")
else:
    print("❌ API Key NO configurada")
    print("   Ejecuta: python scripts/quick_setup_ai_key.py")


