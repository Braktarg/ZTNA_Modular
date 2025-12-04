#!/usr/bin/env python3
"""
Script para configurar la API Key de OpenAI para el AI Intelligence Hub
Funciona en Windows, Linux y Mac
"""

import os
import sys
import platform

def setup_api_key():
    """Configura la API key de OpenAI"""
    print("=" * 60)
    print("CONFIGURACIÓN DEL AI INTELLIGENCE HUB")
    print("=" * 60)
    print()
    
    # Verificar si ya está configurada
    existing_key = os.getenv('OPENAI_API_KEY')
    if existing_key:
        print("⚠ API Key ya está configurada en esta sesión")
        overwrite = input("¿Deseas configurar una nueva? (s/n): ")
        if overwrite.lower() != 's':
            print("Operación cancelada")
            return
    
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
    
    # Validar formato básico
    if not api_key.startswith('sk-'):
        print("⚠ Advertencia: La API Key debería empezar con 'sk-'")
        continue_anyway = input("¿Continuar de todas formas? (s/n): ")
        if continue_anyway.lower() != 's':
            return
    
    # Configurar según el sistema operativo
    system = platform.system()
    
    if system == 'Windows':
        setup_windows(api_key)
    elif system in ['Linux', 'Darwin']:  # Darwin = Mac
        setup_unix(api_key)
    else:
        print(f"⚠ Sistema operativo no soportado: {system}")
        print("Configura manualmente la variable de entorno OPENAI_API_KEY")
        return
    
    print()
    print("✅ API Key configurada")
    print()
    print("IMPORTANTE:")
    print("  - Debes REINICIAR tu terminal para que tome efecto")
    print("  - O ejecuta el servicio en la misma sesión donde configuraste")
    print()
    print("Para verificar:")
    if system == 'Windows':
        print("  echo %OPENAI_API_KEY%")
    else:
        print("  echo $OPENAI_API_KEY")
    print()
    print("Para iniciar el servicio:")
    print("  python ai_intelligence_hub/main.py")

def setup_windows(api_key):
    """Configura en Windows"""
    try:
        import winreg
        
        # Configurar en registro de usuario
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            'Environment',
            0,
            winreg.KEY_SET_VALUE
        )
        winreg.SetValueEx(key, 'OPENAI_API_KEY', 0, winreg.REG_EXPAND_SZ, api_key)
        winreg.CloseKey(key)
        
        # También configurar para la sesión actual
        os.environ['OPENAI_API_KEY'] = api_key
        
        print("✅ Configurado en Windows (requiere reiniciar PowerShell)")
        
    except ImportError:
        print("⚠ No se pudo configurar automáticamente")
        print("Ejecuta manualmente:")
        print(f'  setx OPENAI_API_KEY "{api_key}"')
        print("  O en PowerShell:")
        print(f'  [System.Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "{api_key}", "User")')
        
        # Configurar para sesión actual
        os.environ['OPENAI_API_KEY'] = api_key
        print()
        print("✅ Configurado para esta sesión")

def setup_unix(api_key):
    """Configura en Linux/Mac"""
    home = os.path.expanduser('~')
    shell = os.environ.get('SHELL', '/bin/bash')
    
    if 'zsh' in shell:
        rc_file = os.path.join(home, '.zshrc')
    else:
        rc_file = os.path.join(home, '.bashrc')
    
    # Agregar al archivo rc
    export_line = f'\nexport OPENAI_API_KEY="{api_key}"\n'
    
    try:
        # Leer archivo actual
        with open(rc_file, 'r') as f:
            content = f.read()
        
        # Verificar si ya existe
        if 'OPENAI_API_KEY' in content:
            print(f"⚠ OPENAI_API_KEY ya existe en {rc_file}")
            replace = input("¿Deseas reemplazarla? (s/n): ")
            if replace.lower() == 's':
                # Reemplazar línea existente
                lines = content.split('\n')
                new_lines = []
                for line in lines:
                    if 'OPENAI_API_KEY' in line and 'export' in line:
                        continue
                    new_lines.append(line)
                content = '\n'.join(new_lines)
            else:
                return
        
        # Agregar nueva línea
        with open(rc_file, 'a') as f:
            f.write(export_line)
        
        # Configurar para sesión actual
        os.environ['OPENAI_API_KEY'] = api_key
        
        print(f"✅ Agregado a {rc_file}")
        print("  Ejecuta: source " + rc_file + " para aplicar en esta sesión")
        
    except Exception as e:
        print(f"⚠ Error escribiendo en {rc_file}: {e}")
        print("Configura manualmente:")
        print(f'  echo \'export OPENAI_API_KEY="{api_key}"\' >> {rc_file}')
        
        # Configurar para sesión actual
        os.environ['OPENAI_API_KEY'] = api_key
        print()
        print("✅ Configurado para esta sesión")

if __name__ == "__main__":
    try:
        setup_api_key()
    except KeyboardInterrupt:
        print("\n\nOperación cancelada")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


