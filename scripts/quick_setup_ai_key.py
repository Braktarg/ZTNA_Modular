#!/usr/bin/env python3
"""
Configuración Rápida de API Key para AI Hub
Guarda la API key en un archivo de configuración local
"""

import json
import os
from pathlib import Path

def main():
    print("=" * 60)
    print("CONFIGURACIÓN RÁPIDA - AI INTELLIGENCE HUB")
    print("=" * 60)
    print()
    
    # Crear directorio config si no existe
    config_dir = Path('config')
    config_dir.mkdir(exist_ok=True)
    
    config_file = config_dir / 'ai_hub_config.json'
    
    # Leer configuración existente si existe
    config = {}
    if config_file.exists():
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            if config.get('openai_api_key'):
                print("⚠ API Key ya está configurada en el archivo")
                overwrite = input("¿Deseas reemplazarla? (s/n): ")
                if overwrite.lower() != 's':
                    print("Operación cancelada")
                    return
        except:
            pass
    
    print("Para obtener tu API Key:")
    print("  1. Visita: https://platform.openai.com/api-keys")
    print("  2. Inicia sesión o crea una cuenta")
    print("  3. Crea una nueva secret key")
    print("  4. Copia la key (empieza con sk-proj- o sk-)")
    print()
    
    api_key = input("Ingresa tu API Key de OpenAI: ").strip()
    
    if not api_key:
        print("❌ No se ingresó API Key")
        return
    
    # Validar formato
    if not api_key.startswith('sk-'):
        print("⚠ Advertencia: La API Key debería empezar con 'sk-'")
        continue_anyway = input("¿Continuar de todas formas? (s/n): ")
        if continue_anyway.lower() != 's':
            return
    
    # Guardar en archivo de configuración
    config['openai_api_key'] = api_key
    config['model'] = config.get('model', 'gpt-4-turbo-preview')
    config['use_svm'] = config.get('use_svm', True)
    config['cache_enabled'] = config.get('cache_enabled', True)
    config['cache_ttl'] = config.get('cache_ttl', 300)
    
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print()
        print("✅ API Key guardada en: config/ai_hub_config.json")
        print()
        print("⚠ IMPORTANTE:")
        print("  - Este archivo contiene información sensible")
        print("  - NO lo commitees al repositorio")
        print("  - Agrega 'config/ai_hub_config.json' al .gitignore")
        print()
        print("✅ Ahora puedes iniciar el AI Hub:")
        print("  python ai_intelligence_hub/main.py")
        print()
        
    except Exception as e:
        print(f"❌ Error guardando configuración: {e}")

if __name__ == "__main__":
    main()


